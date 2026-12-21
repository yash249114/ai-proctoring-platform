"""Scraper service — fetches coding problems from popular competitive programming sites."""

import json
import logging
import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def _clean(text: str) -> str:
    """Strip and normalise whitespace."""
    return " ".join(text.split()).strip() if text else ""


def _lc_text(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for sup in soup.find_all("sup"):
        sup.replace_with("^" + sup.get_text())
    for sub in soup.find_all("sub"):
        sub.replace_with("_" + sub.get_text())
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(["p", "pre", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4"]):
        tag.insert_before("\n")
        tag.insert_after("\n")
    text = soup.get_text("").replace("\xa0", " ")
    lines = [ln.strip() for ln in text.split("\n")]
    return "\n".join(ln for ln in lines if ln)


_EX = re.compile(
    r"Input:\s*(?P<i>.*?)\s*Output:\s*(?P<o>.*?)(?:\s*Explanation:\s*(?P<e>.*?))?(?=\n\s*Example\s*\d+\s*:|\n\s*Constraints\s*:|\n\s*Follow[- ]?up|\Z)",
    re.S,
)


def _lc_stdin(example_testcases: str, meta: str) -> list[str]:
    """Split LeetCode's raw example testcases into one stdin block per example."""
    try:
        n = max(1, len(json.loads(meta or "{}").get("params", [])))
    except Exception:
        n = 1
    lines = [ln for ln in (example_testcases or "").split("\n") if ln != ""]
    return ["\n".join(lines[i:i + n]) for i in range(0, len(lines), n)]


def parse_leetcode_question(q: dict) -> dict:
    """Turn a LeetCode GraphQL `question` object into the fields our question form uses."""
    text = _lc_text(q.get("content") or "")
    m = re.search(r"\n?\s*Example\s*\d+\s*:", text)
    description = text[: m.start()].strip() if m else text
    constraints = ""
    c = re.search(r"Constraints\s*:\s*(.*?)(?=\n\s*Follow[- ]?up|\Z)", text, re.S)
    if c:
        constraints = c.group(1).strip()
    follow = re.search(r"(Follow[- ]?up.*)", text, re.S)
    if follow:
        description = (description + "\n\n" + follow.group(1).strip()).strip()
    examples = [
        {"input": " ".join(x.group("i").split()), "output": " ".join(x.group("o").split()), "explanation": " ".join((x.group("e") or "").split())}
        for x in _EX.finditer(text)
    ]
    stdin = _lc_stdin(q.get("exampleTestcases") or "", q.get("metaData") or "")
    for i, ex in enumerate(examples):
        ex["stdin"] = stdin[i] if len(stdin) == len(examples) else ""
    first = examples[0] if examples else {}
    return {
        "title": q.get("title", ""),
        "description": description,
        "constraints": constraints,
        "difficulty": (q.get("difficulty") or "").lower(),
        "tags": [t["name"] for t in (q.get("topicTags") or []) if t.get("name")],
        "examples": examples,
        "sample_input": first.get("stdin") or first.get("input", ""),
        "sample_output": first.get("output", ""),
        "explanation": first.get("explanation", ""),
    }


def _scrape_leetcode_graphql(data: dict) -> dict:
    q = ((data or {}).get("data") or {}).get("question")
    if not q:
        return {"error": "LeetCode has no problem at that URL. Check the link."}
    if not q.get("content"):
        return {"error": "This LeetCode problem is premium-only, so its statement can't be read. Paste it by hand."}
    return parse_leetcode_question(q)


def _leetcode_slug(url: str) -> str | None:
    parts = [p for p in urlparse(url if "//" in url else "https://" + url).path.split("/") if p]
    if "problems" in parts:
        i = parts.index("problems")
        if i + 1 < len(parts):
            return parts[i + 1]
    return None


def _scrape_geeksforgeeks(soup: BeautifulSoup) -> dict:
    title_tag = soup.find("h1") or soup.find("title")
    title = _clean(title_tag.get_text()) if title_tag else ""

    article = soup.find("div", class_="problems_header_content__o_4GI") or soup.find("article") or soup.find("div", class_="text")
    description = _clean(article.get_text()) if article else ""

    return {"title": title, "description": description, "constraints": "",
            "sample_input": "", "sample_output": "", "explanation": ""}


def _scrape_codechef(soup: BeautifulSoup) -> dict:
    title_tag = soup.find("h1") or soup.find("title")
    title = _clean(title_tag.get_text()) if title_tag else ""

    prob = soup.find("div", class_="problem-statement") or soup.find("div", id="problem-statement")
    description = _clean(prob.get_text()) if prob else ""

    return {"title": title, "description": description, "constraints": "",
            "sample_input": "", "sample_output": "", "explanation": ""}


def _scrape_codeforces(soup: BeautifulSoup) -> dict:
    title_tag = soup.find("div", class_="title")
    title = _clean(title_tag.get_text()) if title_tag else ""

    prob = soup.find("div", class_="problem-statement")
    description = ""
    constraints = ""
    sample_input = ""
    sample_output = ""

    if prob:
        # Description paragraphs
        desc_parts = prob.find_all("p")
        description = " ".join(_clean(p.get_text()) for p in desc_parts[:5])

        # Input/output samples
        inp = prob.find("div", class_="input")
        if inp:
            pre = inp.find("pre")
            sample_input = _clean(pre.get_text()) if pre else ""

        out = prob.find("div", class_="output")
        if out:
            pre = out.find("pre")
            sample_output = _clean(pre.get_text()) if pre else ""

    return {"title": title, "description": description, "constraints": constraints,
            "sample_input": sample_input, "sample_output": sample_output, "explanation": ""}


async def scrape_question(url: str) -> dict:
    """Scrape a coding problem from a supported URL. Returns dict or {error: ...}."""
    url = (url or "").strip()
    if url and "//" not in url:
        url = "https://" + url
    domain = url.lower()
    try:
        if "leetcode.com" in domain:
            slug = _leetcode_slug(url)
            if not slug:
                return {"error": "Use a problem link like https://leetcode.com/problems/two-sum/"}
            payload = {
                "operationName": "questionData",
                "variables": {"titleSlug": slug},
                "query": "query questionData($titleSlug: String!) { question(titleSlug: $titleSlug) { title content difficulty isPaidOnly topicTags { name } exampleTestcases metaData } }",
            }
            lc_headers = {**HEADERS, "Content-Type": "application/json", "Referer": f"https://leetcode.com/problems/{slug}/", "Origin": "https://leetcode.com"}
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                resp = await client.post("https://leetcode.com/graphql", json=payload, headers=lc_headers)
            if resp.status_code in (403, 429):
                return {"error": "LeetCode blocked this server (HTTP %d). Try again in a minute, or paste the problem by hand." % resp.status_code}
            resp.raise_for_status()
            result = _scrape_leetcode_graphql(resp.json())
            result["source_url"] = url
            return result

        async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=15) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        if "geeksforgeeks.org" in domain:
            result = _scrape_geeksforgeeks(soup)
        elif "codechef.com" in domain:
            result = _scrape_codechef(soup)
        elif "codeforces.com" in domain:
            result = _scrape_codeforces(soup)
        else:
            return {"error": f"Unsupported platform. Supported: leetcode.com, geeksforgeeks.org, codechef.com, codeforces.com"}

        result["source_url"] = url
        return result

    except httpx.HTTPStatusError as e:
        logger.error("HTTP error scraping %s: %s", url, e)
        return {"error": f"HTTP {e.response.status_code} — could not fetch from this URL. Please fill manually."}
    except Exception as e:
        logger.error("Scrape error for %s: %s", url, e)
        return {"error": "Could not fetch from this URL. Please fill manually."}
