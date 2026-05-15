import unittest

from app.normalizer import host_matches_result, normalize_site_url


class NormalizeSiteUrlTest(unittest.TestCase):
    def test_normalizes_full_url_to_domain(self) -> None:
        result = normalize_site_url("https://www.Example.com/blog/?q=1")

        self.assertEqual(result.domain, "www.example.com")
        self.assertEqual(result.domain_without_www, "example.com")

    def test_normalizes_bare_domain(self) -> None:
        result = normalize_site_url("example.com")

        self.assertEqual(result.domain, "example.com")
        self.assertEqual(result.domain_without_www, "example.com")

    def test_rejects_empty_value(self) -> None:
        with self.assertRaises(ValueError):
            normalize_site_url("  ")

    def test_matches_www_and_non_www(self) -> None:
        target = normalize_site_url("https://example.com")

        self.assertTrue(host_matches_result(target, "https://www.example.com/page"))
        self.assertTrue(host_matches_result(target, "example.com/news"))
        self.assertFalse(host_matches_result(target, "other-example.com"))


if __name__ == "__main__":
    unittest.main()

