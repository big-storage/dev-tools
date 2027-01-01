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
    "birth-support-calculator": ("출산", "Math.round(window.BirthSupportTool.compute({}).total2y) === 25100000 && Math.round(window.BirthSupportTool.compute({fetus:2}).total13) === 77200000"),
    "baby-schedule-calculator": ("예방접종", "window.BabyScheduleTool.checkups('2026-01-01').find(function(x){return x.id==='chk2'}).start === '2026-05-01' && window.BabyScheduleTool.checkups('2026-01-01').find(function(x){return x.id==='chk1'}).end === '2026-02-04'"),
    "yearend-tax-calculator": ("연말정산", "window.YearendTool.cardDeduction(50000000,12000000,4000000,1000000,600000,0,0).deduction === 1690000 && window.YearendTool.pension(50000000,3000000,1000000).credit === 660000"),
    "car-tax-calculator": ("자동차", "window.CarTaxTool.acquisition(35000000,{vat:true,type:'general',kids:0,year:2026}).payable === 2227270 && window.CarTaxTool.annual({type:'general',cc:1600,regYear:2024,taxYear:2026}).total === 276640 && window.CarTaxTool.annual({type:'ev',cc:0,regYear:2026,taxYear:2027}).total === 130000"),
    "year-end-tax-calculator": ("연말정산", "window.YearEndTaxTool.compute({}).decided === 961196 && window.YearEndTaxTool.compute({}).incomeBase === 25741308 && window.YearEndTaxTool.compute({}).diffTotal === -1240250"),
    "housing-subscription-calculator": ("청약", "window.SubscriptionScoreTool.compute({baseDate:'2026-12-20',birth:'1990-03-15',marriage:'2016-05-14',startDirect:'',owned:false,family:2,joinDate:'2014-06-10',spouseYears:0}).total === 51"),
    "mortgage-refinance-calculator": ("대환", "window.MortgageRefinanceTool.compute({balance:300000000,oldRate:4.5,newRate:3.7,oldMonths:240,newMonths:240,oldMethod:'annuity',newMethod:'annuity',feeRate:0.7,extraCost:0}).breakeven === 17"),
    "chinese-gender-calendar": ("황실", "window.ChineseGenderTool.predict({ageMode:'birth',birth:'1993-08-20',cMode:'solar',conception:'2026-10-15'}).gender === '딸' && window.ChineseGenderTool.solarToLunar(2026,10,15).m === 9 && window.ChineseGenderTool.cell(34,9) === 'girl' && window.ChineseGenderTool.chartCounts().boy === 164"),
    "minimum-wage-calculator": ("최저임금", "Math.round(window.MinWageTool.compute({}).monthlyTotal) === 2231714 && Math.round(window.MinWageTool.compute({days:3,hours:5}).monthlyTotal) === 836893 && window.MinWageTool.compute({wage:9000}).shortMonthly > 354570 && window.MinWageTool.compute({includeHoliday:true}).hourly < 8917"),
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

        # hub: 27 tool cards (15 original + 12 converted Chrome-extension drafts), new links present
        hub = browser.new_page(viewport={"width": 1280, "height": 900})
        hub.goto(BASE, wait_until="networkidle")
        check("hub: 27 tool cards", hub.locator(".tool-card").count() == 27, hub.locator(".tool-card").count())
        hrefs = hub.eval_on_selector_all(".tool-card", "els => els.map(e => e.getAttribute('href'))")
        check("hub: new 9 links", all((s + "/") in hrefs for s in ["birth-support-calculator", "baby-schedule-calculator", "yearend-tax-calculator", "car-tax-calculator", "year-end-tax-calculator", "housing-subscription-calculator", "mortgage-refinance-calculator", "chinese-gender-calendar", "minimum-wage-calculator"]), hrefs[-10:])
        check("hub: 12 web-tool links", all((s + "/") in hrefs for s in ["blog-text-checker", "clean-link-helper", "subscription-cost-tracker", "quick-snippet-vault", "json-csv-formatter", "regex-text-toolkit", "workday-timezone-calc", "color-contrast-toolkit", "salary-vat-margin-calc", "image-resize-compress", "markdown-html-studio", "base64-url-hash-toolkit"]), len(hrefs))
        hub.close()

        # inline snippets
        page = browser.new_page(viewport={"width": 360, "height": 780})
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        for slug in TOOLS:
            page.goto(BASE + "../inline-" + slug + ".html", wait_until="networkidle")
            check(f"inline {slug}: renders", page.locator(".post *[class]").count() > 0)
            check(f"inline {slug}: mobile no overflow",
                  not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        check("inline: no page errors", not errs, errs[:3])
        page.close()
        # tab controls inside the inline snippets should switch panes
        page = browser.new_page(viewport={"width": 360, "height": 780})
        for slug in ["baby-schedule-calculator", "yearend-tax-calculator", "car-tax-calculator"]:
            page.goto(BASE + "../inline-" + slug + ".html", wait_until="networkidle")
            btns = page.locator(".tbtn")
            ok = True
            for i in range(btns.count()):
                btns.nth(i).click()
                k = btns.nth(i).get_attribute("data-k")
                ok = ok and page.locator(".tp[data-p='%s']" % k).is_visible()
            check(f"inline {slug}: tabs switch", ok)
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
