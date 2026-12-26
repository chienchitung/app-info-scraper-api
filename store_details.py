"""商店頁上不易用畫面選取器取得的欄位：App 介紹、下載量、上架日期、開發商網站。

任何欄位取不到都回傳 None，不影響其他資料。
"""
import html
import json
import logging
import re
from typing import Dict, Optional
from urllib.request import urlopen

logger = logging.getLogger(__name__)

EMPTY: Dict[str, Optional[str]] = {"description": None, "installs": None, "release_date": None, "website": None}


def ios_details(url: str) -> Dict[str, Optional[str]]:
    """App Store：使用 Apple 官方的查詢介面。Apple 不公開下載量，installs 固定為 None。"""
    match = re.search(r"apps\.apple\.com/(?:([a-z]{2})/)?app/(?:[^/?#]+/)?id(\d+)", url, re.I)
    if not match:
        return dict(EMPTY)
    country = (match.group(1) or "tw").lower()
    try:
        with urlopen(f"https://itunes.apple.com/lookup?id={match.group(2)}&country={country}&lang=zh_tw", timeout=10) as response:
            results = json.load(response).get("results") or [{}]
    except Exception as e:
        logger.warning(f"iOS - 查詢 App 介紹時出錯: {e}")
        return dict(EMPTY)
    app = results[0]
    return {
        **EMPTY,
        "description": app.get("description") or None,
        "release_date": (app.get("releaseDate") or "")[:10] or None,
        "website": app.get("sellerUrl") or None,
    }


def android_details(page: str, json_ld: dict) -> Dict[str, Optional[str]]:
    """Google Play：從已經載入的頁面原始碼讀取，不需要再發一次請求。"""
    details = dict(EMPTY)
    description = re.search(r'data-g-id="description"[^>]*>(.*?)</div>', page, re.S)
    if description:
        text = re.sub(r"<br\s*/?>", "\n", description.group(1))
        details["description"] = html.unescape(re.sub(r"<[^>]+>", "", text)).strip() or None
    # 頁面內嵌資料的格式：["2015年6月1日",[…]],null,null,["10,000,000+",10000000,…
    installs = re.search(r'\["([\d,]+\+)",\d+,\d+,"', page)
    if installs:
        details["installs"] = installs.group(1)
        released = re.search(r'\["(\d{4})年(\d{1,2})月(\d{1,2})日",\[\d+,\d+\]\],null,null,$', page[:installs.start()][-200:])
        if released:
            year, month, day = released.groups()
            details["release_date"] = f"{year}-{int(month):02d}-{int(day):02d}"
    author = json_ld.get("author")
    if isinstance(author, dict):
        details["website"] = author.get("url") or None
    return details
