import time
from bs4 import BeautifulSoup

from gunpost_watcher.scraper import fetch_html, parse_ads
from gunpost_watcher.storage import JsonStore

URL = "https://www.gunpost.ca/ads?key=1897"
CHANNEL_ID = 1234567890  # arbitrary test channel id


def test_e2e(tmp_path):
    """
    Synchronous end-to-end flow:
      1) Fetch real HTML from GunPost search URL.
      2) Parse ads and mark them as seen for a channel watch.
      3) Inject a <article> into the DOM as a "new ad".
      4) Parse again, compute delta, and assert exactly one new ad.
      5) "Post" a message to a collector and assert content contains title + URL.
    """

    # --- 1) Fetch real page
    html_1 = fetch_html(URL)
    assert "<html" in html_1.lower() or "<!doctype" in html_1.lower()

    # --- 2) Parse and mark as seen
    ads_initial = parse_ads(html_1)
    # We expect at least 1 ad in normal conditions; don't fail the test if it's 0, just continue.
    # (Site can be temporarily empty or structure can change.)
    store_path = tmp_path / "store.json"
    store = JsonStore(str(store_path))

    # Add the watch entry for our channel
    store.add(CHANNEL_ID, URL, label="E2E Test Watch")
    # Mark all current ads as seen (simulate first run)
    store.mark_seen(CHANNEL_ID, URL, ads_initial)

    # --- 3) Inject a NEW ad into the HTML we already fetched
    soup = BeautifulSoup(html_1, "html.parser")
    main = soup.find("main", id="block-gunpost-content") or soup.find("main")
    assert main is not None, "GunPost layout: <main id='block-gunpost-content'> not found"

    # Build a <article>
    new_id = f"new-{int(time.time())}"
    new_href = f"https://www.gunpost.ca/ads/{new_id}"
    new_title = "Test New Listing (E2E)"

    art = soup.new_tag("article")
    art.attrs["data-entity-id"] = new_id

    a = soup.new_tag("a", href=new_href)
    a.string = new_title
    art.append(a)

    price_div = soup.new_tag("div")
    price_div["class"] = "price"
    price_div.string = "$999"
    art.append(price_div)

    loc_div = soup.new_tag("div")
    loc_div["class"] = "location"
    loc_div.string = "Testville, QC"
    art.append(loc_div)

    time_tag = soup.new_tag("time")
    time_tag["datetime"] = "2099-01-01T00:00:00Z"
    time_tag.string = "Future"
    art.append(time_tag)

    img = soup.new_tag("img", src="/images/new.jpg")
    art.append(img)

    # Append synthetic article at the end of <main>
    main.append(art)

    # --- 4) Parse again and compute delta vs "seen"
    html_2 = str(soup)
    ads_after = parse_ads(html_2)

    # Find the watch for this channel
    watches = store.list(CHANNEL_ID)
    assert watches, "Watch should exist"
    watch = watches[0]
    seen_keys = set(watch.seen)

    new_ads = [a for a in ads_after if a.key and a.key not in seen_keys]

    # We expect exactly 1 new ad: the new one
    assert len(new_ads) == 1, f"Expected 1 new ad, got {len(new_ads)}"
    new_ad = new_ads[0]
    assert new_ad.id == new_id
    assert new_ad.url == new_href
    assert new_ad.title == new_title

    # --- 5) "Post" to a simple collector (no Discord) and assert content
    class MessageCollector:
        def __init__(self):
            self.messages = []

        def send(self, content: str):
            self.messages.append(content)

    out = MessageCollector()

    out.send(f"1 new ad — {new_ad.title} → {new_ad.url} (${new_ad.price})")

    assert out.messages, "No messages were posted to the collector"
    last_msg = out.messages[-1]
    assert new_title in last_msg
    assert new_href in last_msg
    assert "$999" in last_msg  # price made it through

    # Mark it seen to simulate a successful post
    store.mark_seen(CHANNEL_ID, URL, [new_ad])

    # Now if we compute delta again, there should be none
    watches = store.list(CHANNEL_ID)
    watch = watches[0]
    seen_keys = set(watch.seen)
    none_new = [a for a in ads_after if a.key and a.key not in seen_keys]
    assert len(none_new) == 0, "After marking seen, there should be no new ads"
