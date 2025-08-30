from gunpost_watcher.scraper import parse_ads

def test_parse_ads():
    html = """
    <main id="block-gunpost-content">
      <article data-entity-id="42">
        <a href="/ad/42">Test Ad</a>
        <div class="price">$123</div>
        <div class="location">Toronto</div>
        <time datetime="2025-08-01">Aug 1</time>
        <img src="/img.jpg"/>
      </article>
    </main>
    """
    ads = parse_ads(html)
    assert len(ads)==1
    ad=ads[0]
    assert ad.id == "42"
    assert "Test Ad" in ad.title
    assert ad.price == "$123"
    assert ad.location == "Toronto"
    assert ad.url.endswith("/ad/42")
