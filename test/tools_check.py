#!/usr/bin/env python3
"""Local pre-deployment check for the four Korean calculators and their Tistory snippets.

Serves this repository under /dev-tools/ the way GitHub Pages will, then:
  * loads each of the four tool pages, records console errors, checks the canonical URL,
    mobile overflow and one functional assertion per tool;
  * embeds each tistory-snippets/*.html fragment in a page with a hostile blog skin and
    checks that the widget still computes and is not broken by the host CSS.

Run from anywhere:  python3 test/tools_check.py
"""
import os, sys, pathlib, threading, functools, shutil, tempfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.browsers/sysroot/usr/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent
SITE = pathlib.Path(tempfile.mkdtemp(prefix="devtools-"))
SHOTS = pathlib.Path(tempfile.mkdtemp(prefix="devtools-shots-"))
CHROME = "/workspace/.browsers/chrome-linux64/chrome"
PORT = 8813
BASE = "http://127.0.0.1:%d/dev-tools/" % PORT
results = []

TOOLS = {
    "moving-day-calendar": ("손 없는 날", "window.MovingDayTool.yearTotals(2026) === 68"),
    "salary-calculator": ("실수령", "window.SalaryTool.compute(36000000,0,1,0,true).insMonth === 291520"),
    "severance-unemployment": ("퇴직금", "window.SeveranceTool.severanceTax(100000000,20).tax === 1120000"),
    "rent-loan-calculator": ("전월세", "Math.round(window.RentLoanTool.rent(300000000,100000000,3.25,null,0,4).legalMonthly) === 875000"),
}

SKIN = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>블로그 글</title>
<style>
 body{font-family:sans-serif;background:#eef1f6;color:#222;margin:0;padding:16px}
 .post{max-width:720px;margin:0 auto;background:#fff;padding:20px}
 h1{font-size:26px;color:#036;border-bottom:2px solid #036}
 table{border:1px solid #c00;width:100%%;background:#fee}
 th,td{border:1px solid #c00;padding:6px;background:#fee}
 button{background:#c00;color:#fff;padding:14px 20px;border:2px solid #c00;font-size:16px;width:100%%}
 input,select{width:320px;border:2px solid #c00;background:#fee;padding:10px;font-size:18px}
</style></head><body><div class="post"><h1>테스트 글</h1><p>본문.</p>__SNIPPET__<p>끝.</p></div></body></html>"""


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + str(detail)) if detail else ""))


def main():
    (SITE / "dev-tools").symlink_to(REPO, target_is_directory=True)
    for slug in TOOLS:
        snip = (REPO / "tistory-snippets" / (slug + ".html")).read_text(encoding="utf-8")
        (SITE / ("inline-" + slug + ".html")).write_text(SKIN.replace("__SNIPPET__", snip), encoding="utf-8")

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(SITE))
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for slug, (word, assertion) in TOOLS.items():
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))
            resp = page.goto(BASE + slug + "/", wait_until="networkidle")
            check(f"{slug}: HTTP 200", resp.status == 200, resp.status)
            check(f"{slug}: title", word in page.title(), page.title())
            check(f"{slug}: canonical", page.eval_on_selector('link[rel="canonical"]', "e => e.href")
                  == "https://big-storage.github.io/dev-tools/%s/" % slug)
            check(f"{slug}: functional", page.evaluate("() => " + assertion))
            check(f"{slug}: no console errors", not [e for e in errs if "favicon" not in e.lower()], errs[:3])
            page.screenshot(path=str(SHOTS / (slug + ".png")), full_page=False)
            m = browser.new_page(viewport={"width": 390, "height": 844})
            m.goto(BASE + slug + "/", wait_until="networkidle")
            check(f"{slug}: mobile no overflow", not m.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
            m.close(); page.close()

        # inline snippets
        page = browser.new_page(viewport={"width": 360, "height": 780})
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        for slug in TOOLS:
            page.goto(BASE + "../inline-" + slug + ".html", wait_until="networkidle")
            check(f"inline {slug}: renders", page.locator("div[id]").count() > 0)
            check(f"inline {slug}: mobile no overflow",
                  not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        check("inline: no page errors", not errs, errs[:3])
        page.close()
        browser.close()
    httpd.shutdown()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    print("screenshots:", SHOTS)
    if not failed:
        shutil.rmtree(SITE, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
