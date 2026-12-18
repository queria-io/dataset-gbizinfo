import tempfile
import unittest
from pathlib import Path

import httpx

from main import ACTIVITY_TYPES, DOWNLOAD_TOP, DOWNLOAD_URL, UnexpectedHTML, _download_csv


class TestDownload(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name)
        self.spec = ACTIVITY_TYPES[0]
        self.calls = []

    def download(self, responses):
        def handle(request):
            self.calls.append((request.method, request.headers.get("cookie")))
            if request.method == "GET":
                self.assertEqual(str(request.url), DOWNLOAD_TOP)
                return httpx.Response(200, headers={"Set-Cookie": "JSESSIONID=fresh; Path=/"})
            self.assertEqual(str(request.url), DOWNLOAD_URL)
            status, mime, content = next(responses)
            return httpx.Response(status, headers={"Content-Type": mime}, content=content)

        with httpx.Client(transport=httpx.MockTransport(handle), cookies={"JSESSIONID": "old"}) as client:
            return _download_csv(client, self.spec, "dummy", self.dest)

    def test_expired_session(self):
        path = self.download(iter([(200, "text/html", b"expired"), (200, "text/csv", b"id\n1\n")]))
        self.assertEqual(path.read_bytes(), b"id\n1\n")
        self.assertEqual(self.calls, [("POST", "JSESSIONID=old"), ("GET", None), ("POST", "JSESSIONID=fresh")])

    def test_repeated_html_stops(self):
        with self.assertRaises(UnexpectedHTML):
            self.download(iter([(200, "Text/HTML; charset=UTF-8", b"error")] * 2))
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_forbidden_stops_immediately(self):
        with self.assertRaises(httpx.HTTPStatusError):
            self.download(iter([(403, "text/html", b"denied")]))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_csv_needs_no_refresh(self):
        path = self.download(iter([(200, "text/csv", b"id\n2\n")]))
        self.assertEqual(path.read_bytes(), b"id\n2\n")
        self.assertEqual(len(self.calls), 1)
