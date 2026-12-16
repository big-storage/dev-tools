# Dev Tools

Free, client-side developer and utility web tools, published with GitHub Pages.

Live site: https://big-storage.github.io/dev-tools/

## Tools

| Path | Tool | Status |
|---|---|---|
| `/json-formatter/` | JSON Formatter, Validator & Cleaner | Live |
| `/parental-leave-calculator/` | 출산휴가·육아휴직 계산기 — Korean parental-leave calculator (spouse 20 days, 90/100/120 days, return-to-work dates) | Live |

## Structure

```
dev-tools-repo/
├── index.html              # home hub — tool cards, about, privacy link
├── json-formatter/
│   └── index.html          # single-file JSON tool
├── parental-leave-calculator/
│   └── index.html          # Korean parental-leave calculator (single file)
├── privacy/
│   └── index.html          # privacy policy (advertising/cookie disclosure)
├── 404.html                # not-found page
├── sitemap.xml
├── robots.txt
└── .nojekyll               # serve files as-is, no Jekyll processing
```

Every tool is one self-contained HTML file: styles, script and icon are inline,
there are no external requests, and nothing a visitor pastes is uploaded.

## Adding a tool

1. Create `<tool-slug>/index.html` as a single self-contained page, with
   `canonical` and `og:url` set to `https://big-storage.github.io/dev-tools/<tool-slug>/`.
2. Add a card to `index.html` in the `#tools` grid, and update the count line.
3. Add the URL to `sitemap.xml`.
4. Commit to `main`; GitHub Pages rebuilds automatically.

## Notes

- AdSense: the publisher ID placeholder `ca-pub-XXXXXXXXXXXXXXXX` in
  `json-formatter/index.html` is still unset, and the ad slots are empty.
  Replace it once the AdSense account is connected, and add `ads.txt` at the
  site root when the publisher ID is known.
