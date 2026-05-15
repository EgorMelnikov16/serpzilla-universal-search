from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class NormalizedUrl:
    original: str
    domain: str
    domain_without_www: str


def normalize_site_url(value: str) -> NormalizedUrl:
    raw = (value or "").strip()
    if not raw:
        raise ValueError("Enter a site URL or domain.")

    candidate = raw if "://" in raw else f"https://{raw}"
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("Enter a valid site URL or domain.")

    if host.startswith("www."):
        canonical = host[4:]
    else:
        canonical = host

    return NormalizedUrl(original=raw, domain=host, domain_without_www=canonical)


def host_matches_result(target: NormalizedUrl, result_url: str | None) -> bool:
    if not result_url:
        return False

    try:
        normalized = normalize_site_url(result_url)
    except ValueError:
        return False

    return normalized.domain_without_www == target.domain_without_www

