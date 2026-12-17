# Dev Tools

Free, client-side developer and utility web tools, published with GitHub Pages.

Live site: https://big-storage.github.io/dev-tools/

## Tools

| Path | Tool | Status |
|---|---|---|
| `/json-formatter/` | JSON Formatter, Validator & Cleaner | Live |
| `/parental-leave-calculator/` | 출산휴가·육아휴직 계산기 — Korean parental-leave calculator (spouse 20 days, 90/100/120 days, return-to-work dates) | Live |
| `/moving-day-calendar/` | 이사 손 없는 날 달력 — Korean “no-ghost days” (lunar day ending 9 or 0) for 2024–2033, month calendar + filters | Live |
| `/salary-calculator/` | 연봉 실수령액 계산기 — take-home pay with 2026 Korean insurance rates and income tax | Live |
| `/severance-unemployment/` | 퇴직금 · 실업급여 계산기 — severance pay + severance income tax, and unemployment benefit (120–270 days) | Live |
| `/rent-loan-calculator/` | 전월세 전환율 · 대출 이자 계산기 — deposit↔rent conversion at the legal cap, and loan repayment comparison | Live |

## Structure

```
dev-tools-repo/
├── index.html              # home hub — tool cards, about, privacy link
├── json-formatter/
│   └── index.html          # single-file JSON tool
├── parental-leave-calculator/
│   └── index.html          # Korean parental-leave calculator (single file)
├── moving-day-calendar/
│   └── index.html          # lunar 9·0-day calendar (single file, KASI lunar table inline)
├── salary-calculator/
│   └── index.html          # 2026 take-home pay (single file)
├── severance-unemployment/
│   └── index.html          # severance + unemployment benefit (single file, tabbed)
├── rent-loan-calculator/
│   └── index.html          # rent conversion + loan interest (single file, tabbed)
├── tistory-snippets/       # scoped HTML+CSS+JS widgets for embedding in a Tistory post
│   ├── moving-day-calendar.html
│   ├── salary-calculator.html
│   ├── severance-unemployment.html
│   └── rent-loan-calculator.html
├── privacy/
│   └── index.html          # privacy policy (advertising/cookie disclosure)
├── 404.html                # not-found page
├── sitemap.xml
├── robots.txt              # disallows /dev-tools/tistory-snippets/ (duplicate fragments)
├── test/
│   ├── verify_site.py      # older local check for the first two tools
│   └── tools_check.py      # local check for the four Korean calculators + inline snippets
└── .nojekyll               # serve files as-is, no Jekyll processing
```

Every tool is one self-contained HTML file: styles, script and icon are inline,
there are no external requests, and nothing a visitor pastes is uploaded.

`tistory-snippets/*.html` are the same calculators cut down for inline embedding in a
blog post: every selector is prefixed (`.plmove`, `.plsal`, `.plsev`, `.plrent`), the
styles reset the host skin's `input`/`button`/`table` rules, and each fragment carries its
own `<script>`. They are excluded from search indexing via `robots.txt`.

## Adding a tool

1. Create `<tool-slug>/index.html` as a single self-contained page, with
   `canonical` and `og:url` set to `https://big-storage.github.io/dev-tools/<tool-slug>/`.
2. Add a card to `index.html` in the `#tools` grid, and update the count line.
3. Add the URL to `sitemap.xml`.
4. Commit to `main`; GitHub Pages rebuilds automatically.

## Numbers and sources (Korean calculators)

- **손 없는 날** — 음력 9·10·19·20·29·30일. Lunar month starts are a static table generated
  from KASI 음양력 data (`korean_lunar_calendar` 0.4.0) for 2023–2033. Verified 2026 and 2027
  day-by-day against published 손 없는 날 lists (68 days each, all months matching).
- **4대보험 (2026)** — 국민연금 9.5% (근로자 4.75%, 기준소득월액 상한 659만원·하한 41만원,
  2026.7~2027.6), 건강보험 7.19% (근로자 3.595%), 장기요양 건강보험료의 13.14%, 고용보험 0.9%.
- **소득세 (2026 귀속)** — 근로소득공제 소득세법 §47, 기본세율 §55 (1,400만/5,000만/8,800만/1.5억/3억/5억/10억),
  근로소득세액공제 §59, 자녀세액공제 §59의2 (1명 25만·2명 55만·3명 이상 55만+40만, 2026년 9세 이상).
- **퇴직소득세** — 근속연수공제·환산급여·환산급여공제 (소득세법 §48), `(환산산출세액 ÷ 12 × 근속연수)`,
  지방소득세 10%. Matches the NTS worked example (20 years, ₩100M → ₩1,120,000).
- **실업급여 (2026 이직자)** — 상한 68,100원 (기초일액 113,500원 × 60%), 하한 66,048원
  (최저임금 10,320원 × 8h × 80%), 소정급여일수 120~270일 (고용보험법 별표 1).
- **전월세 전환율** — 주택임대차보호법 §7의2, 시행령 §9: min(연 10%, 기준금리 + 2%).
  기준금리 3.25% (2026.11.26~) → 법정 상한 5.25%.

## Notes

- AdSense: the publisher ID placeholder `ca-pub-XXXXXXXXXXXXXXXX` in
  `json-formatter/index.html` is still unset, and the ad slots are empty.
  Replace it once the AdSense account is connected, and add `ads.txt` at the
  site root when the publisher ID is known.
