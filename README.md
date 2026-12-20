# ANTICEO

Public source for [anticeo.com](https://anticeo.com/), a static news index hosted on GitHub Pages.

## Update pipeline

```bash
python3 crawl_rss.py   # fetch configured feeds into scraper_out.ndjson
python3 build_json.py  # classify stories and build anticeo-news.json
python3 build_site.py  # render index.html, feed.xml, and sitemap.xml
```

The scheduled crawler runs all three steps and deploys the generated site. `build_site.py` uses only the Python standard library; the crawler and JSON builder require `feedparser` and `pyyaml`.

## Discovery and transparency

- Headlines are pre-rendered into `index.html`; `main.js` refreshes them client-side and leaves the static stories in place if the JSON request fails.
- `feed.xml` contains the latest original-story links in RSS format.
- `sitemap.xml` and `robots.txt` support search-engine discovery.
- `about.html` documents the aggregation method and links to the public source configuration.
- `og-image.png` is the 1200 × 630 social-sharing image referenced by the site metadata.
