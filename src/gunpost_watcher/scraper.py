import logging, re
import requests
from bs4 import BeautifulSoup
from .models import Ad

log = logging.getLogger("gunpost_bot.scraper")

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def fetch_html(url: str, timeout: int = 25) -> str:
    log.info("Fetching %s", url)
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text

def _text(node):
    return node.get_text(strip=True) if hasattr(node, "get_text") else (str(node).strip() if node else "")

def _looks_wanted(title: str, price: str) -> bool:
    t = (title or "").strip().lower()
    p = (price or "").strip().lower()
    return p == "wanted" or t.startswith("wanted")

def _truncate(s: str, n: int) -> str:
    if not s:
        return ""
    s = s.strip()
    return s if len(s) <= n else s[: n - 1] + "…"

def parse_ads(html: str):
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main", id="block-gunpost-content") or soup.select_one("main")
    if not main:
        return []

    ads = []
    for art in main.find_all("article"):
        # Title/link (prefer explicit title nodes)
        title_el = (
                art.select_one("h2 a") or
                art.select_one("h3 a") or
                art.select_one(".node__title a, .views-field-title a") or
                art.select_one("h2, h3, .node__title, .views-field-title") or
                None
        )
        link_el = title_el if (title_el and getattr(title_el, "name", "") == "a") else None
        if not link_el:
            link_el = next((a for a in art.find_all("a", href=True)
                            if "gunpost.ca" in a["href"] or a["href"].startswith("/")), None)

        href, title = "", ""
        if link_el:
            href = link_el["href"].strip()
            if href.startswith("/"):
                href = "https://www.gunpost.ca" + href
        raw_title_node = title_el if title_el else link_el
        raw_title = _text(raw_title_node)
        title = (raw_title.splitlines()[0] if raw_title else "").strip()

        # ID
        ad_id = art.get("data-entity-id") or art.get("data-nid") or art.get("data-id")
        if not ad_id and href:
            m = re.search(r"/(\d+)(?:$|[/?#])", href)
            ad_id = m.group(1) if m else href

        # Price / Location / Posted
        price = ""
        price_el = art.find(attrs={"class": re.compile(r"price", re.I)}) or art.find(string=re.compile(r"\$\s*\d"))
        if price_el:
            price = _text(price_el)

        location = ""
        loc_el = art.find(attrs={"class": re.compile(r"(location|region|city)", re.I)})
        if loc_el:
            location = _text(loc_el)

        posted = ""
        t = art.find("time")
        if t:
            posted = t.get("datetime") or _text(t)

        # Thumbnail
        img_url = ""
        img = art.find("img")
        if img and img.get("src"):
            img_url = img["src"]
            if img_url.startswith("//"): img_url = "https:" + img_url
            elif img_url.startswith("/"): img_url = "https://www.gunpost.ca" + img_url

        # Short description (best-effort)
        desc_el = (
                art.select_one(".field-content, .teaser, .excerpt, .node__content p") or
                art.find("p")
        )
        summary = _truncate(_text(desc_el), 300)

        # Skip Wanted
        if _looks_wanted(title, price):
            continue

        ads.append(Ad(
            id=ad_id or "",
            url=href,
            title=title,
            price=price,
            location=location,
            posted=posted,
            image=img_url,
            summary=summary
        ))
    return ads
