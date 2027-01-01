#!/usr/bin/env python3
import json, pathlib, datetime, re
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

# ---------- Inputs ----------
NDJSON = pathlib.Path("scraper_out.ndjson")
OUT    = pathlib.Path("anticeo-news.json")
CFG    = pathlib.Path("categories.yml")   # optional

# Keep each day's lead stable between crawls; rotate at local midnight.
LEAD_TIMEZONE = ZoneInfo("America/Los_Angeles")

# ---------- Optional YAML config ----------
skip_domains = set()
per_domain_cap = 3
max_age_days = 4

# Editorial removals that must not return during a later feed refresh.
EXCLUDED_TITLES = {
    "two friends opened an ice cream shop in an old gas station with $12,000 in 1978. it sold for $326 million 22 years later - parade magazine",
}

try:
    import yaml                      # pip install pyyaml
    if CFG.exists():
        cfg = yaml.safe_load(CFG.read_text(encoding="utf-8")) or {}
        skip_domains = set(cfg.get("skip_domains") or [])
        per_domain_cap = int(cfg.get("per_domain_cap", per_domain_cap))
        max_age_days = int(cfg.get("max_age_days", max_age_days))
except Exception:
    pass

# ---------- Helpers ----------
def _nowz() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")

def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)

def parse_ts(ts: str):
    """Parse RSS (RFC-822) or ISO-8601 timestamps; unparseable -> None."""
    if not ts:
        return None
    try:
        import email.utils
        dt = email.utils.parsedate_to_datetime(ts)
        if dt is None:
            return None
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None

def _host(u: str) -> str:
    h = (urlparse(u or "").hostname or "").lower()
    return h[4:] if h.startswith("www.") else h

def dedupe_by_url(items):
    seen, out = set(), []
    for it in items:
        u = it.get("url","")
        if u and u not in seen:
            out.append(it); seen.add(u)
    return out

# Hosts with a relaxed PER-SECTION cap: news.google.com is a proxy for
# several DISTINCT real sources (site: mirrors), and the caps exist to stop
# one site dominating. Still bounded so one noisy mirror query (name
# collisions, a viral corporate saga) can't flood a section. Exempt from the
# global cap, since the proxied sources genuinely differ.
CAP_LAX_HOSTS = {"news.google.com": 8}

def cap_per_domain(items, max_per: int):
    counts, out = {}, []
    for it in items:
        host = _host(it.get("url",""))
        if it.get("direct") or not host:  # permanent curated links and unknown hosts
            out.append(it); continue
        limit = CAP_LAX_HOSTS.get(host, max_per)
        if counts.get(host, 0) < limit:
            out.append(it)
            counts[host] = counts.get(host, 0) + 1
    return out

def cap_per_domain_global(sections, max_per: int):
    counts = {}
    for sec in sections:
        kept = []
        for it in sec.get("items", []):
            host = _host(it.get("url",""))
            if it.get("direct") or not host or host in CAP_LAX_HOSTS:
                kept.append(it); continue
            if counts.get(host, 0) < max_per:
                kept.append(it)
                counts[host] = counts.get(host, 0) + 1
        sec["items"] = kept
    return sections

# ---------- Section rules ----------
PARTISAN_RIGHT = [
    "maga", "trump", "republican", "republicans", "gop", "conservative",
    "conservatives", "right-wing", "far-right", "vance", "rubio", "rnc",
]
PARTISAN_LEFT = [
    "democrat", "democrats", "democratic", "liberal", "liberals", "progressive",
    "progressives", "left-wing", "dnc", "biden", "harris", "aoc",
    "ocasio-cortez", "bernie sanders",
]

def is_partisan_clash(title: str) -> bool:
    """Require both opposing partisan camps, not merely a political topic."""
    text = (title or "").lower()
    def has_any(keywords):
        return any(re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", text) for kw in keywords)
    return has_any(PARTISAN_RIGHT) and has_any(PARTISAN_LEFT)

# Classification is decoupled from display order (ORDER below). Priority topics
# run first, followed by specific keywords, generic political keywords, and
# finally domain fallbacks. Priority topics also override feed section hints;
# all other intentional feed hints remain pinned by the assignment below.
RULES = [
    {"title":"EPSTEIN",
     "domains":[],
     "keyword_first":True,
     "any":["jeffrey epstein","epstein","jmail","jshred","shredded papers","little st. james"]},
    {"title":"WAR ON CUBA - BECAUSE DJT IS IN THE EPSTEIN FILES",
     "domains":[],
     "keyword_first":True,
     # Rubio is intentionally not a standalone keyword: a Rubio story enters
     # this section only for a curated headline or another regional topic.
     "any":["rubio finds in history","cuba","cuban","havana","venezuela","venezuelan","caracas",
            "latin america","latin american","latam","south america","south american",
            "central america","central american","caribbean",
            "mexico","mexican","brazil","brazilian","argentina","argentine",
            "bolivia","bolivian","chile","chilean","colombia","colombian",
            "ecuador","ecuadorian","peru","peruvian","uruguay","uruguayan",
            "paraguay","paraguayan","nicaragua","nicaraguan","honduras","honduran",
            "guatemala","guatemalan","el salvador","salvadoran","costa rica","costa rican",
            "panama","panamanian","dominican republic","haiti","haitian",
            "puerto rico","puerto rican"]},
    {"title":"MUNICIPAL BANKRUPTCY DUE TO POLICE MISCONDUCT LAWSUITS",
     "domains":[],
     "keyword_first":True,
     "any":["police brutality lawsuit","police brutality lawsuits",
            "police misconduct lawsuit","police misconduct lawsuits",
            "police lawsuit","police lawsuits","police settlement","police settlements",
            "police payout","police payouts","police liability","police liability costs",
            "police misconduct settlement","police misconduct settlements",
            "police brutality settlement","police brutality settlements",
            "bankruptcy due to police","police misconduct bankruptcy",
            "police lawsuit bankruptcy","police settlement bankruptcy"]},
    {"title":"YOU LIVE IN A SHITHOLE COUNTRY",
     "domains":[],
     "any":[
            # US police violence and accountability
            "police brutality","police violence","police killing","police killings",
            "killed by police","shot by police","police shoot","police shot",
            "officer-involved shooting","officer involved shooting",
            "police misconduct","police abuse","excessive force","police accountability",
            "death in police custody","deaths in police custody",
            # Municipal financial collapse
            "municipal bankruptcy","municipal bankruptcies","municipal insolvency",
            "city bankruptcy","city bankruptcies","city goes bankrupt","cities going bankrupt",
            "town bankruptcy","town bankruptcies",
            # Declining US living standards and affordability
            "u.s. cost of living","us cost of living","american cost of living",
            "america's cost of living","cost of living in america",
            "cost of living in the u.s.","cost of living in the us",
            "u.s. standard of living","us standard of living","american standard of living",
            "america's standard of living","standard of living in america",
            "declining standard of living","declining living standards",
            "americans cannot afford","americans can't afford","americans struggling to afford",
            "u.s. affordability crisis","american affordability crisis",
            "u.s. poverty","american poverty","poverty in america",
            "u.s. food insecurity","food insecurity in america","medical debt","eviction crisis",
            # trump family / kushner — specific people and entities
            "jared kushner","kushner","ivanka","donald trump jr","don jr",
            "eric trump","trump organization","trump org","trump family",
            # corruption vocabulary
            "corrupt","corruption","bribery","bribe","graft","grift","grifter",
            "emoluments","kickback","pay to play","pay-to-play",
            "conflict of interest","self-dealing","kleptocracy","cronyism",
            "dark money","revolving door","quid pro quo",
            # legal milestones
            "indictment","indicted","convicted","guilty plea","pleaded guilty",
            "wire fraud","tax fraud","bank fraud","securities fraud",
            "insurance fraud","racketeering",
            # social decay — cuts, infrastructure, debt, homelessness
            "education cuts","cut education","cut funding for education",
            "cut education funding","defund schools","school funding cuts",
            "cuts to schools","slash education","education funding",
            "social welfare","welfare cuts","cuts to welfare","snap cuts",
            "food stamp","food stamps","medicaid cuts","cuts to medicaid",
            "medicare cuts","cuts to medicare","social security cuts",
            "cuts to social security","safety net","safety-net",
            "infrastructure","crumbling","dilapidated","decaying bridges",
            "bridge collapse","water main","lead pipes","pothole","potholes",
            "student loan","student loans","student debt","loan forgiveness",
            "student loan debt","defaulted on student",
            "homeless","homelessness","unhoused","shelter system","tent city",
            # drug crisis / societal collapse
            "fentanyl","fentanyl crisis","fentanyl epidemic","fentanyl deaths",
            "fentanyl overdose","fentanyl trafficking","overdose deaths",
            "overdose epidemic","opioid","opioids","opioid crisis",
            "opioid epidemic","drug overdose","narcan","naloxone",
            "meth epidemic","drug crisis","drug deaths",
            ]},
    {"title":"ICE IS A DRESS REHEARSAL FOR STATE REPRESSION",
     "domains":[],
     "any":["ice agents","abolish ice",
            "immigration and customs enforcement",
            "deportation","deportations","deported","deporting",
            "immigration raid","immigration raids","ice raid","ice raids",
            "detention","detainee","detained","detaining",
            "immigrant","immigrants","immigration","migrant","migrants",
            "asylum","daca","dreamers","sanctuary city","sanctuary cities",
            "border patrol","customs and border protection","cbp",
            "kristi noem","tom homan","greg bovino",
            "masked agents","masked officer","masked officers"]},
    {"title":"SETTLER COLONIAL STATE GENOCIDE",
     "domains":[],
     "keyword_first":True,
     "any":["netanyahu","eisenkot","ben-gvir","ben gvir","bengvir","gvir","itamar",
            "yeshiva","aipac","adl","anti-defamation league",
            "threatens iran","threatened iran","threatens war on iran",
            "strike on iran","strikes on iran","attacked iran","attack iran",
            "bomb iran","bombing iran","war on iran","war with iran",
            "israel threatens","israeli threats"]},
    {"title":"CHUDS VS SHITLIBS",
     "partisan_clash":True,
     "domains":[],
     # Pro-police/bootlicker and Democratic Socialist political coverage fit
     # even without an explicitly named opposing partisan camp.
     "any":["thin blue line","back the blue","blue lives matter",
            "bootlicker","bootlicking","boot licker","boot licking",
            "police worship","pro-police",
            "democratic socialist","democratic socialism",
            "democratic socialists of america","dsa"]},
    {"title":"CULTURE WAR",
     "domains":["religionnews.com","pinknews.co.uk","vox.com","nationalreview.com","theatlantic.com","theguardian.com","tabletmag.com","christianitytoday.com"],
     "any":["lgbt","transgender","trans","religion","church","faith","dei","campus","pronoun","abortion","book ban","school board","drag","culture war","race","crt"]},
    {"title":"URKANAZI NIGHTMARES",
     "domains":[],
     "keyword_first":True,
     "any":["ukraine","ukrainian","zelensky","zelenskyy","kyiv","kiev",
            "azov","bandera","right sector","donetsk","luhansk","lugansk",
            "crimea","crimean","kharkiv","kharkov","odesa","odessa","dnipro",
            "dnepropetrovsk","zaporizhzhia","zaporozhye","kherson","mariupol",
            "bakhmut","avdiivka","pokrovsk"]},
    {"title":"MILITARY INDUSTRIAL COMPLEX",
     "domains":["defenseone.com","twz.com","warontherocks.com","navalnews.com","armytimes.com","aljazeera.com","reuters.com","dw.com","antiwar.com","quincyinst.org","scheerpost.com","venezuelanalysis.com","mintpressnews.com","rss.dw.com","electronicintifada.net"],
     "any":["israel","gaza","palestin","ukraine","nato","pentagon","defense","weapons","missile","airstrike","drone","war","military","army","navy","marines","iran","yemen","hezbollah","taiwan","venezuela"]},
    {"title":"PETE HEGSETH: REPORTED DRUNKENNESS, RAPE ALLEGATION & MILITARY LEGALITY",
     "domains":[],
     "keyword_first":True,
     "any":["pete hegseth","hegseth","jennifer rauchet",
            "unlawful order","unlawful orders","illegal order","illegal orders",
            "refuse illegal orders"]},
    {"title":"PARA POLITICAL INTRIGUE",
     # aclu.org intentionally NOT domain-pinned: its heavy ICE/detention coverage
     # must route to the ICE section by keyword; other ACLU items still match
     # PARA keywords (foia, surveillance, doj, ...) below.
     "domains":["lawfaremedia.org","eff.org","techdirt.com","justsecurity.org","theintercept.com","scheerpost.com","unlimitedhangout.com","dropsitenews.com"],
     "any":["cia","fbi","nsa","surveillance","whistleblower","leak","foia","espionage","spying","spy agency","informant","homeland security","doj","dhs","patriot act","9/11","oklahoma city","okc bombing"]}
]
ORDER = ["CHUDS VS SHITLIBS","MUNICIPAL BANKRUPTCY DUE TO POLICE MISCONDUCT LAWSUITS","YOU LIVE IN A SHITHOLE COUNTRY","CULTURE WAR","MILITARY INDUSTRIAL COMPLEX",
         "PETE HEGSETH: REPORTED DRUNKENNESS, RAPE ALLEGATION & MILITARY LEGALITY","URKANAZI NIGHTMARES","WAR ON CUBA - BECAUSE DJT IS IN THE EPSTEIN FILES","PARA POLITICAL INTRIGUE","SETTLER COLONIAL STATE GENOCIDE",
         "ICE IS A DRESS REHEARSAL FOR STATE REPRESSION","EPSTEIN"]

def classify_priority(title: str, summary: str = "", url: str = ""):
    t = (title or "").lower()
    # Highly specific topic rules beat broad domain defaults and feed-level
    # section hints, keeping Epstein, regional, and settler-colonial stories correctly routed.
    for r in RULES:
        if not r.get("keyword_first"):
            continue
        # Ukraine coverage is often identifiable only from the feed description
        # or article slug when the headline names a city, strike, or negotiation.
        # Other priority topics remain title-only to avoid unrelated rerouting.
        text = " ".join((t, (summary or "").lower(), (url or "").lower())) \
            if r["title"] == "URKANAZI NIGHTMARES" else t
        for kw in (r.get("any") or []):
            if re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", text):
                return r["title"]
    return None


def classify(title: str, url: str, summary: str = "") -> str:
    t = (title or "").lower()
    h = _host(url or "")
    priority = classify_priority(title, summary, url)
    if priority:
        return priority
    # Specific topics come before broad outlet defaults: an NPR immigration
    # story belongs in ICE, and a Guardian Pentagon story belongs in MILITARY.
    for r in RULES:
        if r.get("keyword_first") or r.get("generic"):
            continue
        for kw in (r.get("any") or []):
            if re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", t):
                return r["title"]
    # CHUDS requires an actual partisan clash: both camps must be present.
    for r in RULES:
        if r.get("partisan_clash") and is_partisan_clash(t):
            return r["title"]
    # Generic political terms are still more informative than an outlet-wide
    # default, but must not steal stories from the specific categories above.
    for r in RULES:
        if not r.get("generic"):
            continue
        for kw in (r.get("any") or []):
            if re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", t):
                return r["title"]
    # Domain mappings are fallbacks for stories with no useful topic keyword.
    for r in RULES:
        if h in (r.get("domains") or []):
            return r["title"]
    return "YOU LIVE IN A SHITHOLE COUNTRY"  # default for stories without a themed fit

# ---------- Load items ----------
items = []
if NDJSON.exists():
    for line in NDJSON.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line: continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        u = rec.get("url") or ""
        h = _host(u)
        if h and h in skip_domains:
            continue
        if (rec.get("title") or "").strip().lower() in EXCLUDED_TITLES:
            continue
        items.append({
            "title": rec.get("title") or "",
            "url": u,
            "source": rec.get("source") or h or "",
            "ts": (rec.get("ts") or "") if rec.get("direct") else (rec.get("ts") or _nowz()),
            "section": rec.get("section") or "",
            "summary": rec.get("summary") or "",
            "direct": bool(rec.get("direct")),
            "pinned": bool(rec.get("pinned")),
        })

# ---------- Dedupe, classify, cap ----------
items = dedupe_by_url(items)

# Drop news past its shelf life: feeds re-list the same top stories for days,
# which made the page look frozen. Direct pages are permanent curated links;
# unparseable timestamps are also kept.
cutoff = _now() - datetime.timedelta(days=max_age_days)
items = [it for it in items
         if it.get("direct") or (t := parse_ts(it.get("ts"))) is None or t >= cutoff]

def _ts_key(it):
    if it.get("direct"):
        return 0  # permanent resources never become the daily lead
    t = parse_ts(it.get("ts"))
    return t.timestamp() if t else _now().timestamp() + 86400  # unparseable last


def _section_sort_key(it):
    return (bool(it.get("pinned")), _ts_key(it))


sections_map = {t: [] for t in ORDER}
for it in items:
    bucket = (classify_priority(it.get("title",""), it.get("summary",""), it.get("url",""))
              or it.get("section")
              or classify(it.get("title",""), it.get("url",""), it.get("summary","")))
    it.pop("summary", None)  # routing metadata is not needed by the public site
    sections_map.setdefault(bucket, []).append(it)

sections = []
for title in ORDER:
    lst = sections_map.get(title, [])
    lst.sort(key=_section_sort_key, reverse=True)        # freshest first, so the cap keeps news
    lst = cap_per_domain(lst, per_domain_cap)  # cap inside each section
    sections.append({"title": title, "items": lst})

sections = cap_per_domain_global(sections, per_domain_cap)  # global cap
for sec in sections:
    sec["items"].sort(key=_section_sort_key, reverse=True)  # re-sort after global cap

# ---------- Headline & write ----------
lead_date = _now().astimezone(LEAD_TIMEZONE).date().isoformat()
previous_headline = None
if OUT.exists():
    try:
        previous_news = json.loads(OUT.read_text(encoding="utf-8"))
        candidate = previous_news.get("headline") or {}
        if (previous_news.get("lead_date") == lead_date
                and candidate.get("title") and candidate.get("url")):
            previous_headline = {"title": candidate["title"], "url": candidate["url"]}
    except (OSError, ValueError, TypeError, AttributeError):
        pass

headline_item = None
newest = None
for s in sections:
    for it in s["items"]:
        if newest is None or _ts_key(it) > _ts_key(newest):
            newest = it
if previous_headline:
    headline_item = previous_headline
elif newest:
    headline_item = {"title": newest["title"], "url": newest["url"]}
else:
    headline_item = {"title": "ANTICEO", "url": "https://anticeo.com"}

news = {
    "generated_at": _nowz(),
    "lead_date": lead_date,
    "headline": headline_item,
    "sections": sections,
}

OUT.write_text(json.dumps(news, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Wrote {OUT.name} with {sum(len(s['items']) for s in sections)} items "
      f"(cap={per_domain_cap}/domain; skipped={len(skip_domains)} domains)")
