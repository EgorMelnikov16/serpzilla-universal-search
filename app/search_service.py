from __future__ import annotations

import asyncio
from typing import Any

from app.normalizer import NormalizedUrl, host_matches_result, normalize_site_url
from app.schemas import LINK_TYPES, ApiCredentials, LinkType, SearchBundle, SearchResult
from app.serpzilla_client import SerpzillaApiError, SerpzillaClient


METRIC_FIELDS: tuple[tuple[str, str], ...] = (
    ("sqi", "SQI"),
    ("domainRating", "DR"),
    ("ahrefsDomainRank", "DR"),
    ("mozDomainAuthority", "DA"),
    ("mjCf", "CF"),
    ("mjTf", "TF"),
    ("mozSpamScore", "Spam"),
    ("traffic", "Traffic"),
    ("trafficSemrush", "Semrush traffic"),
    ("trafficAhrefs", "Ahrefs traffic"),
    ("semrushAscore", "Semrush AS"),
    ("semrushDomainsNum", "Semrush domains"),
    ("nofPagesInGoogle", "Google pages"),
    ("nofPagesInYandex", "Yandex pages"),
    ("siteLanguage", "Language"),
    ("worldwideRegion", "Region"),
)


async def run_universal_search(credentials: ApiCredentials, site_url: str) -> SearchBundle:
    target = normalize_site_url(site_url)

    async with SerpzillaClient(credentials) as client:
        tasks = [
            asyncio.create_task(_search_one(client, link_type, target))
            for link_type in LINK_TYPES
        ]
        results = await asyncio.gather(*tasks)

    errors = [result.message for result in results if result.message.startswith("Error:")]
    return SearchBundle(target_domain=target.domain_without_www, results=list(results), errors=errors)


async def _search_one(
    client: SerpzillaClient,
    link_type: LinkType,
    target: NormalizedUrl,
) -> SearchResult:
    try:
        if link_type.permanent_link_type:
            payload = await client.search_permanent(link_type, target.domain_without_www)
            return _map_permanent_result(link_type, target, payload)

        payload = await client.search_rental(link_type, target.domain_without_www)
        return _map_rental_result(link_type, target, payload)
    except SerpzillaApiError as exc:
        return SearchResult(link_type=link_type, message=f"Error: {exc}")
    except Exception as exc:
        return SearchResult(link_type=link_type, message=f"Error: {type(exc).__name__}: {exc}")


def _map_permanent_result(
    link_type: LinkType,
    target: NormalizedUrl,
    payload: dict[str, Any],
) -> SearchResult:
    items = payload.get("items") or []
    matched = _first_matching_item(target, items, url_fields=("fullUrl", "shortUrlFormatted", "url"))
    result = SearchResult(link_type=link_type, raw_count=len(items))

    if not matched:
        result.message = payload.get("message") or "No exact domain match in Articles database."
        return result

    result.found = True
    result.url = matched.get("fullUrl") or matched.get("shortUrlFormatted") or matched.get("url")
    result.price = _read_price(matched, link_type.price_field)
    result.price_label = "one-time"
    result.metrics = _extract_metrics(matched)
    result.ids = {
        "siteId": matched.get("id"),
        "domainId": matched.get("domainId"),
        "searchHistoryId": payload.get("searchHistoryId"),
    }
    result.message = "Found"
    return result


def _map_rental_result(
    link_type: LinkType,
    target: NormalizedUrl,
    payload: dict[str, Any],
) -> SearchResult:
    data = payload.get("data") or {}
    items = data.get("resultList") or []
    matched = _first_matching_item(target, items, url_fields=("url", "shortUrlFormatted"))
    result = SearchResult(link_type=link_type, raw_count=len(items))

    if not matched:
        result.message = payload.get("message") or "No exact domain match in Rental database."
        return result

    result.found = True
    result.url = matched.get("url") or matched.get("shortUrlFormatted")
    result.price = _read_price(matched, link_type.price_field)
    if result.price is None and link_type.key == "rental_sitewide":
        result.price = _sitewide_min_package_price(matched)
    result.price_label = "monthly"
    result.metrics = _extract_metrics(matched)
    result.ids = {
        "siteId": matched.get("siteId") or matched.get("id"),
        "domainId": matched.get("domainId"),
        "pageId": matched.get("id") if link_type.key != "rental_sitewide" else None,
        "searchId": data.get("searchId"),
    }
    result.message = "Found"
    return result


def _first_matching_item(
    target: NormalizedUrl,
    items: list[Any],
    url_fields: tuple[str, ...],
) -> dict[str, Any] | None:
    for item in items:
        if not isinstance(item, dict):
            continue
        for field in url_fields:
            if host_matches_result(target, item.get(field)):
                return item
    return None


def _read_price(item: dict[str, Any], price_field: str | None) -> float | None:
    if price_field:
        value = item.get(price_field)
        if isinstance(value, int | float):
            return float(value)

    value = item.get("price")
    if isinstance(value, int | float):
        return float(value)

    if isinstance(item.get("priceFrom"), int | float):
        return float(item["priceFrom"])
    return None


def _sitewide_min_package_price(item: dict[str, Any]) -> float | None:
    packages = item.get("packetSizeList") or []
    prices: list[float] = []
    for package in packages:
        if not isinstance(package, dict):
            continue
        for key in ("price", "priceFrom", "totalPrice"):
            value = package.get(key)
            if isinstance(value, int | float):
                prices.append(float(value))
    return min(prices) if prices else None


def _extract_metrics(item: dict[str, Any]) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    seen_labels: set[str] = set()
    for field, label in METRIC_FIELDS:
        if label in seen_labels:
            continue
        value = item.get(field)
        if value is not None and value != "":
            metrics[label] = value
            seen_labels.add(label)
    return metrics

