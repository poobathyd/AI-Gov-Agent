"""Offline tests for scanner honesty + SSRF helpers."""
import unittest

import scanner


EXAMPLE_HTML = """<!doctype html>
<html><head><title>Example Domain</title></head>
<body>
<h1>Example Domain</h1>
<p>This domain is for use in illustrative examples in documents.</p>
<p>This page has no privacy policy and no cookie banner.</p>
</body></html>
"""

INDIA_HTML = """<!doctype html>
<html><head><title>Example University</title></head>
<body>
<p>University campus students academic admissions syllabus faculty.</p>
<p>Digital Personal Data Protection Act DPDP UGC AICTE anti-ragging.</p>
</body></html>
"""


class JurisdictionTests(unittest.TestCase):
    def test_unknown_jurisdiction_is_not_india(self):
        self.assertEqual(
            scanner.detect_jurisdiction("www.example.com", "example domain illustrative"),
            "Unknown",
        )
        self.assertNotEqual(
            scanner.detect_jurisdiction("www.example.com", "hello world"),
            "India",
        )

    def test_india_from_tld_or_citation(self):
        self.assertEqual(scanner.detect_jurisdiction("www.foo.ac.in", ""), "India")
        self.assertEqual(
            scanner.detect_jurisdiction("www.example.com", "digital personal data protection act"),
            "India",
        )

    def test_eu_and_us_still_detected(self):
        self.assertEqual(scanner.detect_jurisdiction("www.example.de", ""), "EU")
        self.assertEqual(
            scanner.detect_jurisdiction("www.example.com", "do not sell my personal information"),
            "US",
        )


class SsrfTests(unittest.TestCase):
    def test_localhost_and_loopback_rejected(self):
        blocked = [
            "http://127.0.0.1:8000",
            "http://127.0.0.2/",
            "http://localhost/",
            "http://localhost:3000/secret",
            "http://[::1]/",
        ]
        for url in blocked:
            with self.subTest(url=url):
                with self.assertRaises(scanner.BlockedURL):
                    scanner.assert_public_http_url(url, resolve=False)

    def test_private_and_metadata_rejected(self):
        blocked = [
            "http://10.0.0.1/",
            "http://192.168.1.1/",
            "http://172.16.5.4/",
            "http://169.254.169.254/latest/meta-data/",
            "http://169.254.1.1/",
        ]
        for url in blocked:
            with self.subTest(url=url):
                with self.assertRaises(scanner.BlockedURL):
                    scanner.assert_public_http_url(url, resolve=False)

    def test_non_http_schemes_rejected(self):
        for url in ["file:///etc/passwd", "ftp://example.com/", "javascript:alert(1)", "about:blank"]:
            with self.subTest(url=url):
                with self.assertRaises(scanner.BlockedURL):
                    scanner.assert_public_http_url(url, resolve=False)

    def test_public_http_literal_not_blocked_without_dns(self):
        # 8.8.8.8 is public; we only check the IP literal, no DNS.
        scanner.assert_public_http_url("https://8.8.8.8/", resolve=False)


class AnalyzeHonestyTests(unittest.TestCase):
    def test_generic_site_has_no_default_dpdp_fail_stack(self):
        result = scanner.analyze(
            [("https://www.example.com/", EXAMPLE_HTML)],
            "https://www.example.com/",
        )
        self.assertEqual(result["jurisdiction"], "Unknown")
        self.assertNotEqual(result["jurisdiction"], "India")
        labels = [f["label"] for f in result["frameworks"]]
        self.assertFalse(any("DPDP" in x for x in labels), labels)
        keys = [c["key"] for c in result["controls"]]
        self.assertNotIn("dpdp", keys)
        self.assertFalse(any(c["framework"] == "DPDP" and c["result"] == "Fail" for c in result["controls"]))

    def test_india_citation_still_gets_dpdp_control(self):
        result = scanner.analyze(
            [("https://www.example.ac.in/", INDIA_HTML)],
            "https://www.example.ac.in/",
        )
        self.assertEqual(result["jurisdiction"], "India")
        keys = [c["key"] for c in result["controls"]]
        self.assertIn("dpdp", keys)
        labels = [f["label"] for f in result["frameworks"]]
        self.assertTrue(any("DPDP" in x for x in labels), labels)


if __name__ == "__main__":
    unittest.main()
