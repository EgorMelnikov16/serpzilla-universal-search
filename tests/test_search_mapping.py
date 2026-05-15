import unittest

from app.normalizer import normalize_site_url
from app.schemas import LINK_TYPES
from app.search_service import _map_permanent_result, _map_rental_result


class SearchMappingTest(unittest.TestCase):
    def test_maps_permanent_exact_domain_match(self) -> None:
        link_type = next(item for item in LINK_TYPES if item.key == "permanent_in_the_news")
        payload = {
            "searchHistoryId": "history-1",
            "items": [
                {"id": 1, "fullUrl": "https://not-example.com", "priceNews": 100},
                {
                    "id": 2,
                    "domainId": 20,
                    "fullUrl": "https://www.example.com",
                    "priceNews": 55.5,
                    "domainRating": 72,
                    "mozDomainAuthority": 41,
                    "traffic": 1200,
                },
            ],
        }

        result = _map_permanent_result(link_type, normalize_site_url("example.com"), payload)

        self.assertTrue(result.found)
        self.assertEqual(result.price, 55.5)
        self.assertEqual(result.price_label, "one-time")
        self.assertEqual(result.ids["siteId"], 2)
        self.assertEqual(result.metrics["DR"], 72)

    def test_maps_rental_exact_domain_match(self) -> None:
        link_type = next(item for item in LINK_TYPES if item.key == "rental_niche_edits")
        payload = {
            "done": True,
            "data": {
                "searchId": 99,
                "resultList": [
                    {
                        "id": 10,
                        "siteId": 5,
                        "domainId": 50,
                        "url": "https://example.com/page",
                        "price": 3.25,
                        "mjCf": 11,
                        "mjTf": 8,
                    }
                ],
            },
        }

        result = _map_rental_result(link_type, normalize_site_url("www.example.com"), payload)

        self.assertTrue(result.found)
        self.assertEqual(result.price, 3.25)
        self.assertEqual(result.price_label, "monthly")
        self.assertEqual(result.ids["pageId"], 10)
        self.assertEqual(result.metrics["CF"], 11)

    def test_returns_not_found_when_only_similar_domains_exist(self) -> None:
        link_type = next(item for item in LINK_TYPES if item.key == "permanent_publisher_article")
        payload = {
            "items": [
                {"id": 1, "fullUrl": "https://example.org", "priceReview": 100},
                {"id": 2, "fullUrl": "https://myexample.com", "priceReview": 200},
            ],
        }

        result = _map_permanent_result(link_type, normalize_site_url("example.com"), payload)

        self.assertFalse(result.found)
        self.assertIsNone(result.price)


if __name__ == "__main__":
    unittest.main()

