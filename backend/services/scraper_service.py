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
SITES = ("leetcode.com", "geeksforgeeks.org", "codechef.com", "codeforces.com")
LEETCODE_QUERY = (
    "query questionData($titleSlug: String!) { question(titleSlug: $titleSlug) "
    "{ title content difficulty isPaidOnly exampleTestcaseList metaData topicTags { name } } }"
)


def _site(url: str) -> str | None:
    """The supported site this URL belongs to. Matches the host only, so other hosts can't be fetched."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https"):
        return None
    return next((s for s in SITES if host == s or host.endswith("." + s)), None)


def _clean(text: str) -> str:
    """Strip and normalise whitespace."""
    return " ".join(text.split()).strip() if text else ""


def _lines(text: str) -> str:
    """Tidy spacing but keep line breaks, which matter in samples and constraints."""
    lines = [ln.replace("\xa0", " ").rstrip() for ln in (text or "").replace("\r\n", "\n").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for sup in soup.find_all("sup"):
        sup.insert(0, "^")
    for li in soup.find_all("li"):
        li.insert(0, "- ")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "pre", "li", "div", "h1", "h2", "h3", "h4"]):
        block.append("\n")
    return _lines(soup.get_text())


def _result(title: str, description: str, constraints: str = "", cases: list[dict] | None = None, **extra) -> dict:
    cases = cases or []
    return {
        "title": title, "description": description, "constraints": constraints, "explanation": "",
        "sample_input": cases[0]["input"] if cases else "",
        "sample_output": cases[0]["expected_output"] if cases else "",
        "test_cases": cases, **extra,
    }


def _scrape_leetcode_graphql(data: dict) -> dict:
    question = ((data or {}).get("data") or {}).get("question")
    if not question:
        return {"error": "LeetCode has no problem at this address. Check the link."}
    if not question.get("content"):
        return {"error": "This is a LeetCode Premium problem, so its text can't be imported. Please fill it in manually."}

    text = _html_to_text(question["content"])
    description, _, constraints = text.partition("Constraints:")
    outputs = [_clean(o) for o in re.findall(r"^\s*Output:?[ \t]*\n?[ \t]*(.+)$", description, re.M)]
    inputs = question.get("exampleTestcaseList") or []
    # Only pair them up when every example has both sides; a wrong pairing would fail correct answers.
    cases = (
        [{"input": i, "expected_output": o} for i, o in zip(inputs, outputs)] if len(inputs) == len(outputs) else []
    )

    description = description.strip()
    try:
        params = json.loads(question.get("metaData") or "{}").get("params") or []
    except ValueError:
        params = []
    if params:
        listed = ", ".join(f"{p.get('name')} ({p.get('type')})" for p in params)
        description += (
            f"\n\nInput format: read from standard input, one value per line, in this order: {listed}. "
            "Strings are in double quotes, lists are in JSON form, and booleans are lowercase true or false.\nOutput format: print only the answer."
        )
    return _result(
        question.get("title", ""), description, constraints.strip(), cases,
        difficulty=(question.get("difficulty") or "medium").lower(),
        tags=[t["name"] for t in question.get("topicTags") or []],
    )


def _scrape_geeksforgeeks(soup: BeautifulSoup) -> dict:
    title_tag = soup.find("h1") or soup.find("title")
    title = _clean(title_tag.get_text()).split(" | ")[0] if title_tag else ""

    article = (
        soup.find("div", class_=re.compile(r"^problems_problem_content"))
        or soup.find("article") or soup.find("div", class_="text")
    )
    if article:
        description = _html_to_text(str(article))
    else:
        meta = soup.find("meta", attrs={"name": "description"})
        description = _lines(meta.get("content", "")) if meta else ""
    return _result(title, description)


def _scrape_codechef(data: dict) -> dict:
    if data.get("status") != "success" or not data.get("body"):
        return {"error": "CodeChef has no public problem at this address. Check the link."}
    parts = data.get("problemComponents") or {}
    if parts.get("statement"):
        description = "\n\n".join(
            f"{label}{parts[key]}" for key, label in
            (("statement", ""), ("inputFormat", "Input format:\n"), ("outputFormat", "Output format:\n")) if parts.get(key)
        )
        cases = [
            {"input": _lines(c.get("input", "")), "expected_output": _lines(c.get("output", ""))}
            for c in parts.get("sampleTestCases") or [] if not c.get("isDeleted")
        ]
        return _result(data.get("problem_name", ""), _html_to_text(description), _html_to_text(parts.get("constraints") or ""), cases)
    return _result(data.get("problem_name", ""), _html_to_text(data["body"]))


def _pre_text(node) -> str:
    pre = node.find("pre") if node else None
    if not pre:
        return ""
    for br in pre.find_all("br"):
        br.replace_with("\n")
    rows = pre.find_all("div")
    return _lines("\n".join(d.get_text() for d in rows) if rows else pre.get_text())


def _scrape_codeforces(soup: BeautifulSoup) -> dict:
    prob = soup.find("div", class_="problem-statement")
    if not prob:
        return {"error": "Codeforces didn't return the problem. Please fill it in manually."}
    title_tag = prob.find("div", class_="title")
    cases = [
        {"input": _pre_text(i), "expected_output": _pre_text(o)}
        for i, o in zip(prob.find_all("div", class_="input"), prob.find_all("div", class_="output"))
    ]
    description = "\n\n".join(_clean(p.get_text()) for p in prob.find_all("p"))
    return _result(_clean(title_tag.get_text()) if title_tag else "", description, "", cases)


async def _fetch(url: str, site: str) -> dict:
    path = [p for p in urlparse(url).path.split("/") if p]
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=15) as client:
        if site == "leetcode.com":
            if "problems" not in path or path[-1] == "problems":
                return {"error": "Use a problem link, like https://leetcode.com/problems/two-sum/"}
            resp = await client.post(
                "https://leetcode.com/graphql",
                json={"operationName": "questionData", "query": LEETCODE_QUERY,
                      "variables": {"titleSlug": path[path.index("problems") + 1]}},
                headers={"Accept": "application/json", "Referer": "https://leetcode.com/", "Origin": "https://leetcode.com"},
            )
            resp.raise_for_status()
            return _scrape_leetcode_graphql(resp.json())

        if site == "codechef.com":
            if "problems" not in path or path[-1] == "problems":
                return {"error": "Use a problem link, like https://www.codechef.com/problems/FLOW001"}
            i = path.index("problems")
            contest = path[i - 1] if i else "PRACTICE"
            resp = await client.get(f"https://www.codechef.com/api/contests/{contest}/problems/{path[i + 1]}")
            resp.raise_for_status()
            return _scrape_codechef(resp.json())

        resp = await client.get(url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        return _scrape_geeksforgeeks(soup) if site == "geeksforgeeks.org" else _scrape_codeforces(soup)


async def scrape_question(url: str) -> dict:
    """Scrape a coding problem from a supported URL. Returns dict or {error: ...}."""
    url = url.strip()
    if "://" not in url:
        url = f"https://{url}"
    site = _site(url)
    if not site:
        return {"error": f"Unsupported site. Supported: {', '.join(SITES)}"}
    try:
        result = await _fetch(url, site)
    except httpx.HTTPStatusError as e:
        logger.warning("HTTP error scraping %s: %s", url, e)
        if e.response.status_code == 403:
            return {"error": f"{site} blocks automatic imports (HTTP 403). Please copy the problem in manually."}
        return {"error": f"{site} answered HTTP {e.response.status_code}. Check the link or fill the question in manually."}
    except Exception as e:  # noqa: BLE001
        logger.error("Scrape error for %s: %s", url, e)
        return {"error": "Could not fetch from this URL. Please fill the question in manually."}
    if "error" in result:
        return result
    if not result["description"]:
        return {"error": f"Couldn't find the problem text on {site}. Please fill the question in manually."}
    return {**result, "source_url": url}
