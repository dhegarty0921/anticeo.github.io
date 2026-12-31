#!/usr/bin/env python3
"""Render ANTICEO's static HTML, RSS feed, and sitemap from the news JSON."""

import datetime
import email.utils
import html
import json
import pathlib
import re
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
NEWS_PATH = ROOT / "anticeo-news.json"
INDEX_PATH = ROOT / "index.html"
FEED_PATH = ROOT / "feed.xml"
SITEMAP_PATH = ROOT / "sitemap.xml"
SITE_URL = "https://anticeo.com/"
LOCAL_TIMEZONE = ZoneInfo("America/Los_Angeles")


def valid_http_url(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = urlparse(value.strip())
    except ValueError:
        return None
    return value.strip() if parsed.scheme in {"http", "https"} and parsed.netloc else None


def clean_text(value, fallback=""):
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def parse_date(value):
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(str(value))
        if parsed is not None:
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        parsed = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def host_name(url):
    return (urlparse(url).hostname or "").removeprefix("www.").upper()


def date_label(date):
    return f"{date.strftime('%b')} {date.day}, {date.year}"


def updated_label(date):
    hour = date.strftime("%I").lstrip("0") or "0"
    return f"{date_label(date)}, {hour}:{date:%M %p %Z}"


def relative_time(published, reference_date):
    if not published or not reference_date:
        return ""
    elapsed_minutes = int((reference_date - published).total_seconds() // 60)
    if elapsed_minutes < 0:
        return "JUST IN"
    if elapsed_minutes < 60:
        return f"{max(1, elapsed_minutes)} MIN AGO"
    elapsed_hours = elapsed_minutes // 60
    if elapsed_hours < 24:
        return f"{elapsed_hours} HR AGO"
    return date_label(published)


def is_new(published, reference_date):
    if not published or not reference_date:
        return False
    age = reference_date - published
    return datetime.timedelta(0) <= age <= datetime.timedelta(hours=24)


def story_html(item, reference_date):
    url = valid_http_url(item.get("url"))
    title = clean_text(item.get("title"))
    if not url or not title:
        return ""

    published = parse_date(item.get("ts"))
    source = clean_text(item.get("source"), host_name(url))
    badge = ""
    if is_new(published, reference_date):
        badge = ' <span class="new-badge" aria-label="New in the last 24 hours">NEW</span>'

    time_html = ""
    relative = relative_time(published, reference_date)
    if published and relative:
        iso_date = published.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
        time_html = f'<time datetime="{html.escape(iso_date, quote=True)}">{html.escape(relative)}</time>'

    return f'''<li class="story">
  <a class="story-link" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(title)}</a>{badge}
  <div class="story-meta"><span>{html.escape(source)}</span>{time_html}</div>
</li>'''


def section_media_html(title):
    if title == "ICE IS A DRESS REHEARSAL FOR STATE REPRESSION":
        return '''<div class="section-media section-media-trio">
  <img src="./ice-1-square.png" alt="Person in a knit cap and red scarf seated behind the wheel of a car" width="205" height="205" loading="lazy" decoding="async">
  <img src="./ice-2-square.png" alt="Smiling bearded person with glasses in blue medical scrubs beside an American flag" width="403" height="403" loading="lazy" decoding="async">
  <img src="./ice-3-square.png" alt="Smiling person wearing a backward turquoise cap and matching hoodie" width="475" height="475" loading="lazy" decoding="async">
</div>'''
    if title == "EPSTEIN":
        return '''<div class="section-media section-media-single">
  <img src="./epstein-meme.png" alt="Photograph of Jeffrey Epstein and Donald Trump standing together" width="860" height="573" loading="lazy" decoding="async">
</div>'''
    if title == "SETTLER COLONIAL STATE GENOCIDE":
        return '''<div class="section-media section-media-single">
  <img src="./settler-colonial-meme.png" alt="Social media post reading: I read somewhere that if you repeat a lie enough times, it becomes Israel." width="680" height="529" loading="lazy" decoding="async">
</div>'''
    if title == "PETE HEGSETH: REPORTED DRUNKENNESS, RAPE ALLEGATION & MILITARY LEGALITY":
        return '''<div class="section-media section-media-single">
  <img src="./hegseth-meme.png" alt="Two-panel image of Pete Hegseth drinking from a bottle and speaking" width="796" height="796" loading="lazy" decoding="async">
</div>'''
    if title == "MILITARY INDUSTRIAL COMPLEX":
        return '''<div class="section-media section-media-single">
  <video autoplay muted loop controls playsinline preload="auto" width="720" height="824" aria-label="Autoplaying Military Industrial Complex video meme">
    <source src="./military-industrial-complex.mp4" type="video/mp4">
    <a href="./military-industrial-complex.mp4">Watch the video</a>
  </video>
</div>'''
    if title == "WAR ON CUBA - BECAUSE DJT IS IN THE EPSTEIN FILES":
        return '''<div class="section-media section-media-single">
  <img src="./cuba-meme.webp" alt="Meme for the War on Cuba - Because DJT Is in the Epstein Files section" width="972" height="965" loading="lazy" decoding="async">
</div>'''
    if title == "YOU LIVE IN A SHITHOLE COUNTRY":
        return '''<div class="section-media section-media-single">
  <img src="./country-meme.webp" alt="Meme for the You Live in a Shithole Country section" width="482" height="427" loading="lazy" decoding="async">
</div>'''
    if title == "CULTURE WAR":
        return '''<div class="section-media section-media-single">
  <img src="./culture-war-meme.webp" alt="Cartoon of a wealthy man watching two people argue in a glass enclosure, captioned &quot;They got you fighting a culture war to stop you from fighting a class war&quot;" width="546" height="680" loading="lazy" decoding="async">
</div>'''
    if title != "CHUDS VS SHITLIBS":
        return ""
    return '''<div class="section-media">
  <img src="./chuds-meme.webp" alt="Three caricatured men gathered around a basement computer, one wearing a red Make America Great Again cap" width="1080" height="810" loading="lazy" decoding="async">
  <video autoplay muted loop controls playsinline preload="auto" width="1280" height="720" aria-label="Autoplaying video: Shitlibs all over the world today">
    <source src="./shitlibs-today.mp4" type="video/mp4">
    <a href="./shitlibs-today.mp4">Watch the video</a>
  </video>
</div>'''


def section_html(section, reference_date):
    items = section.get("items") if isinstance(section, dict) else None
    if not isinstance(items, list):
        return "", 0
    stories = [story_html(item, reference_date) for item in items if isinstance(item, dict)]
    stories = [story for story in stories if story]
    if not stories:
        return "", 0
    title = clean_text(section.get("title"), "LATEST HEADLINES")
    media = section_media_html(title)
    if media:
        media = "\n".join(f"  {line}" for line in media.splitlines()) + "\n"
    markup = f'''<section class="news-section">
  <h2 class="section-title">{html.escape(title)}</h2>
{media}  <ul class="story-list">{''.join(stories)}</ul>
</section>'''
    return markup, len(stories)


def replace_region(document, name, replacement):
    start = f"<!-- STATIC_{name}_START -->"
    end = f"<!-- STATIC_{name}_END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    updated, count = pattern.subn(f"{start}\n{replacement}\n{end}", document, count=1)
    if count != 1:
        raise RuntimeError(f"Missing static region: {name}")
    return updated


def render_index(news):
    generated_at = parse_date(news.get("generated_at")) or datetime.datetime.now(datetime.timezone.utc)
    local_generated = generated_at.astimezone(LOCAL_TIMEZONE)

    headline = news.get("headline") or {}
    lead_url = valid_http_url(headline.get("url"))
    lead_title = clean_text(headline.get("title"))
    lead_count = 0
    lead_markup = ""
    if lead_url and lead_title:
        lead_count = 1
        lead_markup = f'''<section class="lead" id="lead" aria-labelledby="lead-title">
  <p class="eyebrow">Top Story</p>
  <a id="lead-link" href="{html.escape(lead_url, quote=True)}" target="_blank" rel="noopener noreferrer">
    <h2 id="lead-title">{html.escape(lead_title)}</h2>
  </a>
  <p class="lead-source" id="lead-source">Via {html.escape(host_name(lead_url))} ↗</p>
  <p class="lead-rotation">Top story updates daily at midnight Pacific</p>
</section>'''
    else:
        lead_markup = '''<section class="lead" id="lead" aria-labelledby="lead-title" hidden>
  <p class="eyebrow">Top Story</p>
  <a id="lead-link" href="./" rel="home"><h2 id="lead-title">ANTICEO</h2></a>
  <p class="lead-source" id="lead-source"></p>
  <p class="lead-rotation">Top story updates daily at midnight Pacific</p>
</section>'''

    columns = [{"markup": [], "count": 0} for _ in range(3)]
    section_count = 0
    sections = news.get("sections") if isinstance(news.get("sections"), list) else []
    for section in sections:
        if not isinstance(section, dict):
            continue
        markup, count = section_html(section, generated_at)
        if not count:
            continue
        target = min(columns, key=lambda column: column["count"])
        target["markup"].append(markup)
        target["count"] += count
        section_count += count

    columns_html = "".join(
        f'<div class="news-column">{"".join(column["markup"])}</div>' for column in columns
    )
    grid_markup = f'<div class="news-grid" id="news-grid" aria-label="Latest headlines">{columns_html}</div>'
    if not section_count:
        grid_markup = '<div class="news-grid" id="news-grid" aria-label="Latest headlines" hidden></div>'

    document = INDEX_PATH.read_text(encoding="utf-8")
    document = replace_region(document, "LEAD", lead_markup)
    document = replace_region(document, "NEWS", grid_markup)
    document, count = re.subn(
        r'<span id="story-count">.*?</span>',
        f'<span id="story-count">{lead_count + section_count} headlines / Updated {html.escape(updated_label(local_generated))}</span>',
        document,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError("Missing story-count element")
    document, count = re.subn(
        r'<span id="current-date">.*?</span>',
        f'<span id="current-date">{html.escape(date_label(local_generated))}</span>',
        document,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError("Missing current-date element")
    INDEX_PATH.write_text(document, encoding="utf-8")
    return lead_count + section_count


def rss_date(date):
    return email.utils.format_datetime(date.astimezone(datetime.timezone.utc), usegmt=True)


def build_feed(news):
    generated_at = parse_date(news.get("generated_at")) or datetime.datetime.now(datetime.timezone.utc)
    items = []
    for section in news.get("sections") or []:
        if not isinstance(section, dict):
            continue
        for item in section.get("items") or []:
            if not isinstance(item, dict):
                continue
            url = valid_http_url(item.get("url"))
            title = clean_text(item.get("title"))
            if not url or not title:
                continue
            items.append((section.get("title") or "News", item))

    # Curated direct pages are permanent and must not be pushed out of the
    # RSS feed by the 50-story news cap.
    direct_items = [pair for pair in items if pair[1].get("direct")]
    news_items = [pair for pair in items if not pair[1].get("direct")]
    news_items.sort(
        key=lambda pair: (parse_date(pair[1].get("ts")) or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)).timestamp(),
        reverse=True,
    )
    items = direct_items + news_items[:50]

    atom_namespace = "http://www.w3.org/2005/Atom"
    ET.register_namespace("atom", atom_namespace)
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "ANTICEO — Accountability News Index"
    ET.SubElement(channel, "link").text = SITE_URL
    ET.SubElement(channel, "description").text = "A continuously updated index of accountability journalism, politics, culture, and power, linking directly to original reporting."
    ET.SubElement(channel, "language").text = "en-us"
    ET.SubElement(channel, "lastBuildDate").text = rss_date(generated_at)
    ET.SubElement(channel, "generator").text = "ANTICEO"
    ET.SubElement(channel, f"{{{atom_namespace}}}link", {
        "href": f"{SITE_URL}feed.xml",
        "rel": "self",
        "type": "application/rss+xml",
    })

    for section_title, item in items:
        entry = ET.SubElement(channel, "item")
        ET.SubElement(entry, "title").text = clean_text(item.get("title"))
        ET.SubElement(entry, "link").text = valid_http_url(item.get("url"))
        ET.SubElement(entry, "guid", {"isPermaLink": "true"}).text = valid_http_url(item.get("url"))
        published = parse_date(item.get("ts"))
        if published:
            ET.SubElement(entry, "pubDate").text = rss_date(published)
        ET.SubElement(entry, "category").text = section_title
        source = clean_text(item.get("source"), host_name(item.get("url")))
        ET.SubElement(entry, "description").text = f"Via {source}. Read the original story from the publisher."

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ")
    tree.write(FEED_PATH, encoding="utf-8", xml_declaration=True)
    return len(items)


def build_sitemap(news):
    generated_at = parse_date(news.get("generated_at")) or datetime.datetime.now(datetime.timezone.utc)
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", namespace)
    urlset = ET.Element(f"{{{namespace}}}urlset")
    home = ET.SubElement(urlset, f"{{{namespace}}}url")
    ET.SubElement(home, f"{{{namespace}}}loc").text = SITE_URL
    ET.SubElement(home, f"{{{namespace}}}lastmod").text = generated_at.date().isoformat()
    about = ET.SubElement(urlset, f"{{{namespace}}}url")
    ET.SubElement(about, f"{{{namespace}}}loc").text = f"{SITE_URL}about.html"
    tree = ET.ElementTree(urlset)
    ET.indent(tree, space="  ")
    tree.write(SITEMAP_PATH, encoding="utf-8", xml_declaration=True)


def main():
    news = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
    headline_count = render_index(news)
    feed_count = build_feed(news)
    build_sitemap(news)
    print(f"Rendered {headline_count} static headlines, {feed_count} RSS items, and sitemap.xml")


if __name__ == "__main__":
    main()
