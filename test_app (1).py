"""Run:  python -m unittest"""
import os
import tempfile
import unittest
from contextlib import closing

from app import app, db


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DATABASE=os.path.join(self.tmp.name, "t.db"))
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def send(self, **data):
        self.client.get("/contact")
        with self.client.session_transaction() as s:
            data["csrf_token"] = s["csrf_token"]
        return self.client.post("/contact", data=data)

    def count(self):
        with closing(db()) as conn:
            return conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

    def test_pages(self):
        for url, code in [("/", 200), ("/about", 200), ("/contact", 200), ("/nope", 404)]:
            self.assertEqual(self.client.get(url).status_code, code, url)

    def test_message_saved(self):
        r = self.send(name="A", email="a@example.com", message="hi")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.count(), 1)

    def test_bad_input(self):
        r = self.send(name="<b>x</b>", email="bad", message="hi")
        self.assertEqual(r.status_code, 400)
        self.assertNotIn(b"<b>x</b>", r.data)
        self.assertEqual(self.count(), 0)

    def test_missing_token(self):
        self.assertEqual(self.client.post("/contact", data={"name": "A"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
