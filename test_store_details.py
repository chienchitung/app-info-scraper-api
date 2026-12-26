import io
import json
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
import store_details

PAGE = (
    '<div class="bARER" data-g-id="description" inert>第一行 &amp; 優惠<br><br><b>第二段</b></div>'
    '["2015年6月1日",[1433168282,805000000]],null,null,["10,000,000+",10000000,17824827,"1,000萬+"]'
)


def test_android_details():
    assert store_details.android_details(PAGE, {"author": {"url": "https://example.com"}}) == {
        "description": "第一行 & 優惠\n\n第二段",
        "installs": "10,000,000+",
        "release_date": "2015-06-01",
        "website": "https://example.com",
    }


def test_android_details_missing():
    assert store_details.android_details("<html></html>", {}) == store_details.EMPTY


def test_ios_details():
    body = {"results": [{"description": "介紹", "releaseDate": "2015-04-06T02:37:39Z", "sellerUrl": "https://example.com"}]}
    with patch("store_details.urlopen", return_value=io.BytesIO(json.dumps(body).encode())) as request:
        details = store_details.ios_details("https://apps.apple.com/tw/app/name/id959841107")
    assert "id=959841107&country=tw" in request.call_args[0][0]
    assert details == {"description": "介紹", "installs": None, "release_date": "2015-04-06", "website": "https://example.com"}


def test_ios_details_failure():
    with patch("store_details.urlopen", side_effect=OSError):
        assert store_details.ios_details("https://apps.apple.com/tw/app/id1") == store_details.EMPTY


def test_missing_store_is_not_scraped():
    called = []

    async def fake(func, url, *args):
        called.append(url)
        return {"url": url}

    with patch.object(main, "run_scrape", fake), TestClient(main.app) as client:
        for body in ({"ios_urls": ["a"]}, {"ios_urls": ["a"], "android_urls": None}, {"ios_urls": ["a"], "android_urls": [""]}):
            assert client.post("/scrape/all", json=body).json() == {"ios_results": [{"url": "a"}], "android_results": []}
        assert client.post("/scrape/all", json={"android_urls": ["b"]}).json() == {"ios_results": [], "android_results": [{"url": "b"}]}
    assert called == ["a", "a", "a", "b"]
