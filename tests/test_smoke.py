
import base64
import re
import unittest

from ltlf2dfa_web import app


class WebsiteSmokeTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_pages(self):
        for path in ("/", "/about", "/ltlf_syntax", "/pltlf_syntax"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)

    def test_dfa_conversion(self):
        for formula in ("F a", "G a", "O a"):
            with self.subTest(formula=formula):
                response = self.client.post(
                    "/dfa",
                    data={"inputFormula": formula},
                )

                self.assertEqual(response.status_code, 200)

                html = response.get_data(as_text=True)
                match = re.search(
                    r'html\(atob\("([^"]+)"\)\)',
                    html,
                )

                self.assertIsNotNone(match, "SVG Base64 not found")

                svg = base64.b64decode(
                    match.group(1),
                    validate=True,
                ).decode("utf-8")

                self.assertIn("<svg", svg)
                self.assertIn("</svg>", svg)

    def test_empty_formula(self):
        response = self.client.post(
            "/dfa",
            data={"inputFormula": ""},
        )
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
