import requests
import time
import logging

import db

log = logging.getLogger(__name__)

API_URL = "https://en.wikipedia.org/w/api.php"
NAMESPACE_PREFIXES = (
    "Wikipedia:", "Help:", "Special:", "Talk:", "File:",
    "Category:", "Template:", "Portal:", "Draft:", "Module:",
    "MediaWiki:", "User:", "User talk:", "Wikipedia talk:",
    "Template talk:", "Category talk:", "File talk:", "Help talk:",
)
HEADERS = {"User-Agent": "WikiChainFinder/1.0 (educational project)"}
MAX_RETRIES = 3
BACKOFF_BASE = 1


def _request_with_retry(params):
    for attempt in range(MAX_RETRIES):
        resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=15)
        if resp.status_code == 429:
            time.sleep(BACKOFF_BASE * (2 ** attempt))
            continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError("Wikipedia API rate limit exceeded after retries")


def _strip_anchor(title):
    return title.split("#")[0]


def _is_main_namespace(title):
    return not any(title.startswith(p) for p in NAMESPACE_PREFIXES)


def get_outgoing_links(title):
    links = set()
    params = {
        "action": "query",
        "titles": title,
        "prop": "links",
        "pllimit": "max",
        "plnamespace": "0",
        "format": "json",
    }

    while True:
        data = _request_with_retry(params)
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            for link in page.get("links", []):
                t = _strip_anchor(link["title"])
                if t and _is_main_namespace(t):
                    links.add(t)

        if "continue" in data:
            params["plcontinue"] = data["continue"]["plcontinue"]
        else:
            break

    return list(links)


def get_backlinks(title):
    links = set()
    params = {
        "action": "query",
        "list": "backlinks",
        "bltitle": title,
        "bllimit": "max",
        "blnamespace": "0",
        "format": "json",
    }

    while True:
        data = _request_with_retry(params)
        for bl in data.get("query", {}).get("backlinks", []):
            t = _strip_anchor(bl["title"])
            if t and _is_main_namespace(t):
                links.add(t)

        if "continue" in data:
            params["blcontinue"] = data["continue"]["blcontinue"]
        else:
            break

    return list(links)


def get_outgoing_links_cached(title):
    try:
        if db.is_outgoing_fetched(title):
            return db.get_cached_outgoing(title)
    except Exception:
        log.warning("Cache read failed for outgoing links: %s", title)

    links = get_outgoing_links(title)

    try:
        db.store_outgoing(title, links)
    except Exception:
        log.warning("Cache write failed for outgoing links: %s", title)

    return links


def get_backlinks_cached(title):
    try:
        if db.is_incoming_fetched(title):
            return db.get_cached_incoming(title)
    except Exception:
        log.warning("Cache read failed for backlinks: %s", title)

    links = get_backlinks(title)

    try:
        db.store_incoming(title, links)
    except Exception:
        log.warning("Cache write failed for backlinks: %s", title)

    return links


def article_exists(title):
    params = {
        "action": "query",
        "titles": title,
        "format": "json",
    }
    data = _request_with_retry(params)
    pages = data.get("query", {}).get("pages", {})
    for page_id in pages:
        if page_id == "-1":
            return False
    return True
