import logging
import re
import requests
from bs4 import BeautifulSoup
from .models import Ad

log = logging.getLogger("gunpost_watcher.scraper")

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def fetch_html(url: str, timeout: int = 25) -> str:
    log.info("Fetching %s", url)
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text

def parse_ads(html: str):
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main", id="block-gunpost-content") or soup.select_one("main")
    if not main:
        return []
    ads = []
    for art in main.find_all("article"):
        ad_id = art.get("data-entity-id") or art.get("data-nid") or art.get("data-id")

        link_el = next((a for a in art.find_all("a", href=True) if "gunpost.ca" in a["href"] or a["href"].startswith("/")), None)
        href, title = "", ""
        if link_el:
            href = link_el["href"]
            if href.startswith("/"): href = "https://www.gunpost.ca" + href
            title = link_el.get_text(strip=True)

        if not ad_id and href:
            m = re.search(r"/(\d+)(?:$|[/?#])", href)
            ad_id = m.group(1) if m else href

        def _txt(o): return o.get_text(strip=True) if hasattr(o, "get_text") else str(o).strip()
        price_el = art.find(attrs={"class": re.compile(r"price", re.I)}) or art.find(string=re.compile(r"\$\s*\d"))
        price = _txt(price_el) if price_el else ""
        loc_el = art.find(attrs={"class": re.compile(r"(location|region|city)", re.I)})
        location = _txt(loc_el) if loc_el else ""
        t = art.find("time")
        posted = t.get("datetime") or _txt(t) if t else ""
        img = art.find("img")
        img_url = ""
        if img and img.get("src"):
            img_url = img["src"]
            if img_url.startswith("//"): img_url = "https:" + img_url
            elif img_url.startswith("/"): img_url = "https://www.gunpost.ca" + img_url

        ads.append(Ad(ad_id or "", href, title, price, location, posted, img_url))
    return ads
