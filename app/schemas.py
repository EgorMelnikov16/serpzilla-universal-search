from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ApiCredentials:
    login: str
    api_token: str
    project_id: int
    url_id: int


@dataclass(frozen=True)
class LinkType:
    key: str
    label: str
    family: str
    permanent_link_type: str | None = None
    rent_start_path: str | None = None
    rent_result_path: str | None = None
    requires_project_id: bool = False
    requires_url_id: bool = False
    price_field: str | None = None


@dataclass
class SearchResult:
    link_type: LinkType
    found: bool = False
    url: str | None = None
    price: float | None = None
    price_label: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    ids: dict[str, Any] = field(default_factory=dict)
    message: str = ""
    raw_count: int = 0


@dataclass
class SearchBundle:
    target_domain: str
    results: list[SearchResult]
    errors: list[str] = field(default_factory=list)


LINK_TYPES: tuple[LinkType, ...] = (
    LinkType(
        key="rental_niche_edits",
        label="Niche Edits",
        family="Rental",
        rent_start_path="/rest/SearchRent/rent/table/urlId/{url_id}",
        rent_result_path="/rest/SearchRent/rent/table/getResult/jobHandleId/{job_handle_id}/rentSearchMetaData/{meta_data}",
        requires_url_id=True,
        price_field="price",
    ),
    LinkType(
        key="rental_contextual",
        label="Contextual",
        family="Rental",
        rent_start_path="/rest/SearchRent/context/table/urlId/{url_id}",
        rent_result_path="/rest/SearchRent/context/table/getResult/jobHandleId/{job_handle_id}/rentSearchMetaData/{meta_data}",
        requires_url_id=True,
        price_field="price",
    ),
    LinkType(
        key="rental_sitewide",
        label="Sitewide",
        family="Rental",
        rent_start_path="/rest/SearchRent/sitewide/projectId/{project_id}",
        rent_result_path="/rest/SearchRent/sitewide/getResult/jobHandleId/{job_handle_id}/rentSearchMetaData/{meta_data}",
        requires_project_id=True,
        price_field="priceFrom",
    ),
    LinkType(
        key="permanent_advertiser_article",
        label="Advertiser Article",
        family="Articles",
        permanent_link_type="news",
        requires_project_id=True,
        price_field="priceArticle",
    ),
    LinkType(
        key="permanent_publisher_article",
        label="Publisher Article",
        family="Articles",
        permanent_link_type="review",
        requires_project_id=True,
        price_field="priceReview",
    ),
    LinkType(
        key="permanent_in_the_news",
        label="In the News",
        family="Articles",
        permanent_link_type="link",
        requires_project_id=True,
        price_field="priceNews",
    ),
    LinkType(
        key="permanent_in_the_archives",
        label="In the Archives",
        family="Articles",
        permanent_link_type="archive",
        requires_project_id=True,
        price_field="priceArchive",
    ),
)

