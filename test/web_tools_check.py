#!/usr/bin/env python3
"""Local pre-deployment check for the 12 Chrome-extension drafts converted to web tools.

Serves this repository under /dev-tools/ the way GitHub Pages will, then for each
converted tool checks:
  * HTTP 200, title keyword, canonical URL, h1 present
  * top/bottom hub back links
  * no console errors / page errors
  * zero external network requests (privacy: everything runs in the browser)
  * functional assertion on the embedded core module
  * 390px mobile + 1280px desktop horizontal overflow
  * localStorage-backed chrome.storage shim works and persists across reload
"""
import functools
import os
import pathlib
import re
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.browsers/sysroot/usr/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent
SITE = pathlib.Path(tempfile.mkdtemp(prefix="devtools-web-"))
SHOTS = pathlib.Path(os.environ.get("WEB_TOOLS_SHOTS") or tempfile.mkdtemp(prefix="devtools-web-shots-"))
SHOTS.mkdir(parents=True, exist_ok=True)
CHROME = "/workspace/.browsers/chrome-linux64/chrome"
PORT = 8817
BASE = "http://127.0.0.1:%d/dev-tools/" % PORT
results = []

# slug -> (title keyword, core assertion)
TOOLS = {
    "blog-text-checker": (
        "블로그 글자수",
        "window.BlogTextCore.countNoSpace('가 나\\n다') === 3 && window.BlogTextCore.analyzeText('가나다 라마').charsNoSpace === 5",
    ),
    "clean-link-helper": (
        "클린 링크",
        "window.CleanLinkCore.cleanUrl('https://shop.example.com/item/123?utm_source=newsletter&utm_medium=email&id=55').cleanUrl === 'https://shop.example.com/item/123?id=55' && typeof window.QrCore !== 'undefined'",
    ),
    "subscription-cost-tracker": (
        "구독",
        "window.SubscriptionCostCore.summarize([{id:'a',name:'넷플릭스',amount:17000,currency:'KRW',cycle:'monthly',payDay:25,startMonth:1,category:'ott',memo:'',url:''},{id:'b',name:'ChatGPT Plus',amount:20,currency:'USD',cycle:'monthly',payDay:30,startMonth:1,category:'ai',memo:'',url:''}],1400,'2026-12-23').monthlyTotal === 45000",
    ),
    "quick-snippet-vault": (
        "템플릿",
        "window.QuickSnippetCore.extractVariables('안녕 {{이름}}님 {{날짜}}').join(',') === '이름,날짜' && window.QuickSnippetCore.applyVariables('안녕 {{이름}}님', {이름:'대현'}) === '안녕 대현님'",
    ),
    "json-csv-formatter": (
        "JSON",
        "window.JsonCsvCore.jsonToCsv([{a:1,b:'x'},{a:2,b:'y'}]).csv === 'a,b\\r\\n1,x\\r\\n2,y' && window.JsonCsvCore.toMarkdownTable([{a:1}]).md.indexOf('| a |') === 0",
    ),
    "regex-text-toolkit": (
        "정규식",
        "window.RegexTextCore.replaceAll('사과 바나나 사과','사과','g','배').output === '배 바나나 배' && window.RegexTextCore.replaceAll('2026.12.25','(\\\\d{4})\\\\.(\\\\d{1,2})\\\\.(\\\\d{1,2})','g','$1-$2-$3').output === '2026-12-25'",
    ),
    "workday-timezone-calc": (
        "근무일",
        "window.WorkdayTzCore.addBusinessDays('2026-12-24',1,{}).endDate === '2026-12-28' && window.WorkdayTzCore.addBusinessDays('2026-12-24',5,{}).endDate === '2027-01-04'",
    ),
    "color-contrast-toolkit": (
        "색상",
        "Math.abs(window.ColorToolkitCore.contrastRatio('#000000','#ffffff') - 21) < 1e-9 && window.ColorToolkitCore.toAllFormats('#FF0000').hex.toLowerCase() === '#ff0000'",
    ),
    "salary-vat-margin-calc": (
        "마진율",
        "window.SalaryCalcCore.calcVat({mode:'add',amount:10000,rate:10}).vat === 1000 && window.SalaryCalcCore.calcFreelance({mode:'net',amount:1000000,rate:3.3}).net === 967000",
    ),
    "image-resize-compress": (
        "이미지",
        "window.ImageResizeCore.calcTargetSize(800,600,{mode:'width',width:400}).height === 300 && window.ImageResizeCore.calcTargetSize(999,333,{mode:'width',width:500}).width === 500",
    ),
    "markdown-html-studio": (
        "마크다운",
        "window.MarkdownStudioCore.renderMarkdown('# 제목').indexOf('<h1') !== -1 && window.MarkdownStudioCore.htmlToMarkdown('<h2>소제목</h2>').indexOf('## 소제목') !== -1",
    ),
    "base64-url-hash-toolkit": (
        "Base64",
        "window.EncodeToolkitCore.encodeBase64('안녕하세요').output === '7JWI64WV7ZWY7IS47JqU' && window.EncodeToolkitCore.decodeBase64('7JWI64WV7ZWY7IS47JqU').output === '안녕하세요' && window.EncodeToolkitCore.parseEpoch('1798761600').ms === 1798761600000 && window.EncodeToolkitCore.urlDecode('%ED%95%9C%EA%B8%80','comp').output === '한글'",
    ),
}


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + str(detail)) if detail else ""))


def main():
    (SITE / "dev-tools").symlink_to(REPO, target_is_directory=True)
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(SITE))
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        for slug, (word, assertion) in TOOLS.items():
            page = ctx.new_page()
            errs, foreign = [], []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on(
                "request",
                lambda r: foreign.append(r.url)
                if not (r.url.startswith(BASE) or r.url.startswith("data:")) else None,
            )
            resp = page.goto(BASE + slug + "/", wait_until="networkidle")
            check(f"{slug}: HTTP 200", resp.status == 200, resp.status)
            check(f"{slug}: title keyword", word in page.title(), page.title())
            check(
                f"{slug}: canonical",
                page.eval_on_selector('link[rel="canonical"]', "e => e.href")
                == "https://big-storage.github.io/dev-tools/%s/" % slug,
            )
            check(f"{slug}: single h1", page.locator("h1").count() == 1, page.locator("h1").count())
            check(
                f"{slug}: top hub link",
                page.locator("header.dt-top a.dt-brand[href='../']").count() == 1
                and page.locator(".dt-crumbs a[href='../']").count() == 1,
            )
            check(
                f"{slug}: bottom hub link",
                page.locator("footer.dt-foot a[href='../']").count() == 1
                and page.locator("footer.dt-foot a[href='../privacy/']").count() == 1,
            )
            check(f"{slug}: no console errors", not errs, errs[:3])
            check(f"{slug}: no external requests", not foreign, foreign[:3])
            try:
                fn = page.evaluate("() => (" + assertion + ")")
            except Exception as e:  # noqa: BLE001
                fn = "error: %s" % e
            check(f"{slug}: functional", fn is True, fn)
            # storage shim present + promise API
            shim = page.evaluate(
                "() => !!(window.chrome && chrome.storage && chrome.storage.local && typeof chrome.storage.local.get === 'function')"
            )
            check(f"{slug}: storage shim", shim)
            check(
                f"{slug}: desktop no overflow",
                not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"),
                page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"),
            )
            page.screenshot(path=str(SHOTS / (slug + "-desktop.png")), full_page=False)
            page.close()

            m = ctx.new_page()
            m.set_viewport_size({"width": 390, "height": 844})
            merrs = []
            m.on("pageerror", lambda e: merrs.append(str(e)))
            m.goto(BASE + slug + "/", wait_until="networkidle")
            check(
                f"{slug}: mobile 390 no overflow",
                not m.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"),
                m.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"),
            )
            check(f"{slug}: mobile no page errors", not merrs, merrs[:2])
            m.screenshot(path=str(SHOTS / (slug + "-390.png")), full_page=False)
            m.close()

        # hub checks
        hub = ctx.new_page()
        hub.goto(BASE, wait_until="networkidle")
        cards = hub.locator(".tool-card")
        hrefs = hub.eval_on_selector_all(".tool-card", "els => els.map(e => e.getAttribute('href'))")
        check("hub: 27 tool cards", cards.count() == 27, cards.count())
        missing = [s for s in list(TOOLS) + ["json-formatter"] if (s + "/") not in hrefs]
        check("hub: all new + json links", not missing, missing)
        check("hub: categories", hub.locator(".cat-head").count() == 4, hub.locator(".cat-head").count())
        for slug in TOOLS:
            hub.goto(BASE + slug + "/", wait_until="networkidle")
            hub.click("header.dt-top a.dt-brand")
            hub.wait_for_load_state("networkidle")
            ok = hub.url.rstrip("/").endswith("/dev-tools")
            if not ok:
                check(f"{slug}: back link lands on hub", False, hub.url)
        check("hub: back navigation from all", True)
        hub.close()

        # persistence check with the shim on clean-link-helper (settings saved to localStorage)
        p = ctx.new_page()
        p.goto(BASE + "clean-link-helper/", wait_until="networkidle")
        p.evaluate("() => chrome.storage.local.set({ clh_settings: { preserve: ['keepme'] } })")
        p.reload(wait_until="networkidle")
        got = p.evaluate("() => chrome.storage.local.get('clh_settings').then(d => d.clh_settings && d.clh_settings.preserve && d.clh_settings.preserve[0])")
        check("storage persists across reload", got == "keepme", got)
        p.close()

        # UI smoke: clean-link paste → clean url rendered
        p = ctx.new_page()
        p.goto(BASE + "clean-link-helper/", wait_until="networkidle")
        p.fill("#urlInput", "https://shop.example.com/item/123?utm_source=newsletter&utm_medium=email&id=55")
        p.wait_for_timeout(150)
        txt = p.locator("#cleanUrl").inner_text()
        check("clean-link UI: cleans pasted url", txt.strip() == "https://shop.example.com/item/123?id=55", txt)
        p.close()

        # UI smoke: blog-text-checker textarea → live count
        p = ctx.new_page()
        p.goto(BASE + "blog-text-checker/", wait_until="networkidle")
        p.fill("#draft", "가나다 라마바사")
        p.wait_for_timeout(150)
        cnt = p.locator("#stat-nospace").inner_text()
        check("blog-text UI: live char count", cnt.replace(",", "") == "7", cnt)
        p.close()

        browser.close()
    httpd.shutdown()

    failed = [r for r in results if not r[1]]
    print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
    print("screenshots:", SHOTS)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
