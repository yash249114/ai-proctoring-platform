"""Headless UI smoke test of every ALBUS workflow, using the seeded demo accounts.

Needs: backend + frontend running, `python backend/scripts/seed_demo.py --admin`, and
`pip install playwright && playwright install chromium` (or CHROME=/path/to/chrome).

    python scripts/ui_smoke.py --base http://localhost:5173 [--take-exam] [--shots DIR]

Fails (exit 1) on any uncaught page error, console error, or 5xx API response.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time

import pyotp
from playwright.sync_api import sync_playwright

PW = os.getenv("DEMO_PASSWORD") or "AlbusDemo@2026"
SECRET = os.getenv("DEMO_TOTP_SECRET") or "ALBUSDEMOINTERVIEWKEYFORDEMOS234"
ADMIN_EMAIL = os.getenv("ALBUS_EMAIL", "admin@albus-demo.dev")
ADMIN_PW = os.getenv("ALBUS_PASSWORD", "AlbusAdmin@2026")
IGNORE = re.compile(r"recaptcha|gstatic|favicon|DevTools|WebGL|GPU stall|THREE\.", re.I)

problems: list[str] = []
passed: list[str] = []


def watch(page, tag):
    page.on("pageerror", lambda e: problems.append(f"[{tag}] pageerror: {e}"))
    page.on("console", lambda m: m.type == "error" and not IGNORE.search(m.text) and problems.append(f"[{tag}] console: {m.text[:300]}"))
    page.on("response", lambda r: r.status >= 500 and problems.append(f"[{tag}] {r.status} {r.url}"))


def totp():
    left = 30 - int(time.time()) % 30
    if left < 4:
        time.sleep(left + 1)
    return pyotp.TOTP(SECRET).now()


def mfa(page):
    box = page.get_by_placeholder("000000")
    box.wait_for(timeout=15000)
    box.fill(totp())  # the form auto-submits on 6 digits
    page.wait_for_timeout(500)
    btn = page.get_by_role("button", name=re.compile("^Verify"))
    try:
        if btn.count() and btn.first.is_enabled(timeout=1000):
            btn.first.click(timeout=2000)
    except Exception:  # noqa: BLE001 - already auto-submitted and navigated
        pass


def token(context) -> str:
    for origin in context.storage_state()["origins"]:
        for item in origin["localStorage"]:
            if item["name"] == "token":
                return item["value"]
    return ""


def visit(page, base, path, tag, expect=None):
    page.goto(base + path, wait_until="load")
    page.wait_for_timeout(1500)
    if "Something went wrong" in page.content():
        problems.append(f"[{tag}] error boundary on {path}")
        return
    if expect and not page.get_by_text(expect, exact=False).first.is_visible():
        problems.append(f"[{tag}] {path}: expected text '{expect}' not visible")
        return
    passed.append(f"{tag} {path}")


def student_login(pg, base, who):
    pg.goto(base + "/student/login", wait_until="load")
    pg.get_by_label("Albus ID or email").fill(who)
    pg.locator("input[type=password]").fill(PW)
    pg.get_by_role("button", name="Sign in").click()
    pg.wait_for_url(re.compile("/student/dashboard"), timeout=20000)


def run(base: str, take_exam: bool, shots: str | None):
    with sync_playwright() as p:
        args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
        browser = p.chromium.launch(executable_path=os.getenv("CHROME") or None, args=args)

        def ctx(tag):
            c = browser.new_context(viewport={"width": 1440, "height": 900}, permissions=["camera", "microphone"])
            pg = c.new_page()
            watch(pg, tag)
            return c, pg

        c, pg = ctx("public")
        for path in ["/", "/about", "/contact", "/report", "/login", "/company/register", "/student/register"]:
            visit(pg, base, path, "public")
        c.close()

        c, pg = ctx("company")
        pg.goto(base + "/company/login", wait_until="load")
        pg.get_by_label("Company email").fill("demo.company@albus-demo.dev")
        pg.locator("input[type=password]").fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        mfa(pg)
        pg.wait_for_url(re.compile("/company/dashboard"), timeout=20000)
        passed.append("company login + TOTP")
        for path, txt in [("/company/dashboard", None), ("/company/questions", "Sum of two numbers"),
                          ("/company/questions/create", None), ("/company/assessments/create", None),
                          ("/company/analytics", None), ("/company/ai-dashboard", None),
                          ("/company/students", None), ("/assistant", None)]:
            visit(pg, base, path, "company", txt)
        r = pg.request.get(base + "/api/v1/company/assessments", headers={"Authorization": f"Bearer {token(c)}"})
        j = r.json()
        items = j if isinstance(j, list) else (j.get("assessments") or j.get("items") or [])
        aid = next((a.get("id") for a in items if "Interview Demo" in a.get("title", "")), None)
        if aid:
            visit(pg, base, f"/company/results/{aid}", "company", "Meera Demo")
            visit(pg, base, f"/company/assessments/{aid}/send", "company")
        else:
            problems.append(f"[company] demo assessment not listed ({r.status})")
        if shots:
            pg.goto(base + "/company/dashboard", wait_until="load")
            pg.screenshot(path=f"{shots}/company-dashboard.png")
        c.close()

        c, pg = ctx("candidate")
        student_login(pg, base, "demo.finished@albus-demo.dev")
        passed.append("candidate login")
        for path in ["/student/dashboard", "/student/results", "/student/profile"]:
            visit(pg, base, path, "candidate")
        c.close()

        if take_exam:
            c, pg = ctx("exam")
            student_login(pg, base, "demo.candidate@albus-demo.dev")
            pg.get_by_role("button", name=re.compile("^(Start|Resume)$")).first.click()
            pg.get_by_role("dialog").locator("label:has(input[type=checkbox])").first.click()
            pg.get_by_role("button", name=re.compile("Start assessment|Resume")).last.click()
            pg.wait_for_url(re.compile("/exam/"), timeout=20000)
            pg.wait_for_timeout(3000)
            if shots:
                pg.screenshot(path=f"{shots}/exam.png")
            if "Something went wrong" in pg.content():
                problems.append("[exam] error boundary on exam page")
            else:
                passed.append("exam page loads with proctoring")
                pg.get_by_role("button", name=re.compile("^Submit")).first.click()
                pg.get_by_role("button", name=re.compile("^Submit")).last.click()
                pg.wait_for_url(re.compile("/results/|/student/dashboard"), timeout=30000)
                pg.wait_for_timeout(4000)
                if shots:
                    pg.screenshot(path=f"{shots}/results.png")
                if "Something went wrong" in pg.content():
                    problems.append("[exam] error boundary after submit")
                else:
                    passed.append(f"exam submit -> {pg.url.replace(base, '')}")
            c.close()

        c, pg = ctx("admin")
        pg.goto(base + "/albus/login", wait_until="load")
        pg.get_by_label("Admin email").fill(ADMIN_EMAIL)
        pg.locator("input[type=password]").fill(ADMIN_PW)
        pg.get_by_role("button", name="Sign in").click()
        mfa(pg)
        pg.wait_for_url(re.compile("/albus/dashboard"), timeout=20000)
        passed.append("admin login + TOTP")
        visit(pg, base, "/albus/dashboard", "admin", "Albus Demo Labs")
        c.close()
        browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:5173")
    ap.add_argument("--take-exam", action="store_true")
    ap.add_argument("--shots", default=None, help="directory for screenshots")
    a = ap.parse_args()
    try:
        run(a.base, a.take_exam, a.shots)
    except Exception as e:  # noqa: BLE001
        problems.append(f"aborted: {e}")
    print("PASS:\n  " + "\n  ".join(passed))
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(dict.fromkeys(problems)))
        sys.exit(1)
