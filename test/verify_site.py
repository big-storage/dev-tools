#!/usr/bin/env python3
"""Local pre-deployment check for the dev-tools GitHub Pages site.

Serves the repository under the /dev-tools/ path the way GitHub Pages will,
then loads each page, exercises the JSON tool, records console errors, and
writes review screenshots.
"""
import os
import pathlib
import shutil
import sys
import threading
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.browsers/sysroot/usr/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright  # noqa: E402

REPO = pathlib.Path("/workspace/side-income-tools/dev-tools-repo")
SITE = pathlib.Path("/tmp/devtools-site")
SHOTS = pathlib.Path("/workspace/side-income-tools/dev-tools-repo/test/screenshots")
CHROME = "/workspace/.browsers/chrome-linux64/chrome"
BASE = "http://127.0.0.1:8791/dev-tools/"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + str(detail)) if detail else ""))


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    (SITE / "dev-tools").symlink_to(REPO, target_is_directory=True)
    SHOTS.mkdir(parents=True, exist_ok=True)

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(SITE))
    httpd = ThreadingHTTPServer(("127.0.0.1", 8791), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))

        # ---- home hub ----
        page.goto(BASE, wait_until="networkidle")
        check("home: title", "Dev Tools" in page.title(), page.title())
        check("home: h1 present", page.locator("h1").count() == 1)
        cards = page.locator(".tool-card")
        check("home: tool cards", cards.count() >= 4, cards.count())
        live = page.locator("a.tool-card.live")
        check("home: live card count", live.count() == 1)
        check("home: live card href", live.first.get_attribute("href") == "json-formatter/")
        check("home: privacy link", page.locator('a[href="privacy/"]').count() >= 2)
        page.screenshot(path=str(SHOTS / "local-home-dark.png"), full_page=True)

        before = page.evaluate("document.documentElement.getAttribute('data-theme')")
        page.click("#themeToggle")
        page.wait_for_timeout(200)
        after = page.evaluate("document.documentElement.getAttribute('data-theme')")
        check("home: theme toggle switches", before != after and after in ("dark", "light"), f"{before} -> {after}")
        page.screenshot(path=str(SHOTS / "local-home-light.png"), full_page=False)
        page.click("#themeToggle")

        # ---- follow the card to the tool ----
        page.click("a.tool-card.live")
        page.wait_for_load_state("networkidle")
        check("tool: url", page.url == BASE + "json-formatter/", page.url)
        check("tool: loaded heading", "JSON Formatter" in page.locator("h1").inner_text())
        check("tool: canonical", page.eval_on_selector('link[rel="canonical"]', "e => e.href")
              == "https://big-storage.github.io/dev-tools/json-formatter/")
        check("tool: all-tools nav", page.locator('nav.main-nav a[href="../"]').count() == 1)
        check("tool: privacy policy link", page.locator('footer a[href="../privacy/"]').count() == 1)

        # ---- exercise the tool ----
        page.evaluate("window.JSONToolkit.setText('{\"a\":1,\"b\":[1,2,3],\"c\":{\"d\":true}}')")
        page.wait_for_timeout(150)
        page.click("#btnFormat")
        page.wait_for_timeout(200)
        text = page.evaluate("window.JSONToolkit.getText()")
        check("tool: format pretty-prints", "\n  \"a\": 1" in text, repr(text[:40]))
        page.click("#btnMinify")
        page.wait_for_timeout(200)
        check("tool: minify collapses", page.evaluate("window.JSONToolkit.getText()") == '{"a":1,"b":[1,2,3],"c":{"d":true}}')
        page.evaluate("window.JSONToolkit.setText(\"{'a':'b', ok:True, list:[1,2,],}\")")
        page.wait_for_timeout(150)
        page.click("#btnFix")
        page.wait_for_timeout(250)
        st = page.evaluate("window.JSONToolkit.getStatus()")
        check("tool: fix repairs broken JSON", st["cls"] == "ok", st["text"])
        page.click("#tabTree")
        page.wait_for_timeout(300)
        tree = page.evaluate("window.JSONToolkit.getTreeText()")
        check("tool: tree renders", "a" in tree and "b" in tree, tree[:40])
        page.click("#tabEditor")
        page.screenshot(path=str(SHOTS / "local-tool-dark.png"), full_page=False)

        # ---- privacy ----
        page.goto(BASE + "privacy/", wait_until="networkidle")
        check("privacy: title", "Privacy Policy" in page.title())
        body = page.inner_text("article")
        for phrase in ["browser", "AdSense", "cookies", "GitHub Pages", "Last updated"]:
            check(f"privacy: mentions {phrase}", phrase.lower() in body.lower())
        page.screenshot(path=str(SHOTS / "local-privacy-dark.png"), full_page=False)

        # ---- 404 ----
        r = page.goto(BASE + "does-not-exist/", wait_until="networkidle")
        check("404: served", r.status == 404, r.status)

        # ---- mobile hub ----
        m = browser.new_page(viewport={"width": 390, "height": 844})
        m.goto(BASE, wait_until="networkidle")
        hscroll = m.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        check("mobile home: no horizontal overflow", not hscroll)
        m.screenshot(path=str(SHOTS / "local-home-mobile.png"), full_page=True)

        check("no console errors", not [e for e in errors if "favicon" not in e.lower()], errors[:3])
        browser.close()

    httpd.shutdown()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
