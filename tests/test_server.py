import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from httpx import ASGITransport, AsyncClient
from server import create_app


class BrowserBoundary(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        (directory / "index.html").write_text('<meta name="demo-key" content="__DEMO_KEY__">')
        self.origin = "http://127.0.0.1:5179"
        transport = ASGITransport(app=create_app(5179, directory))
        self.client = await self.enterAsyncContext(AsyncClient(transport=transport, base_url=self.origin))
        self.home = await self.client.get("/")
        self.key = re.search('content="([^"]+)"', self.home.text)[1]
        self.headers = {"Origin": self.origin, "X-Demo-Key": self.key}

    async def request(self, data):
        return await self.client.post("/api/day", json=data, headers=self.headers)

    async def test_block_unexpected_origin_or_missing_key(self):
        for headers in ({}, {"Origin": self.origin}, {"X-Demo-Key": self.key},
                        {**self.headers, "Origin": "https://unrelated.invalid"},
                        {**self.headers, "Origin": "null"},
                        {**self.headers, "X-Demo-Key": "invalid"}):
            result = await self.client.post("/api/day", headers=headers, json={"action": "reset"})
            self.assertEqual(result.status_code, 403)

    async def test_host_and_browser_headers(self):
        self.assertEqual((await self.client.get("/", headers={"Host": "unrelated.invalid"})).status_code, 403)
        self.assertEqual(self.home.headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", self.home.headers["Content-Security-Policy"])
        self.assertIn("connect-src 'self'", self.home.headers["Content-Security-Policy"])
        self.assertNotEqual(self.key, "__DEMO_KEY__")
        for path in ("/.env", "/docs", "/openapi.json", "/server.py", "/api/toggl/profile"):
            self.assertEqual((await self.client.get(path)).status_code, 404)

    async def test_reject_extra_fields_unlisted_actions_and_oversize_input(self):
        for data in ({"action": "preview", "hours": 10}, {"action": "connect"},
                     {"action": "map", "item": 123, "version": 1},
                     {"action": "apply", "review": "demo", "url": "https://example.invalid"},
                     {"action": "map", "item": True, "version": 1}):
            self.assertIn((await self.request(data)).status_code, (400, 422))
        self.assertEqual((await self.request({"action": "x" * 3000})).status_code, 413)

    async def test_approval_is_bound_to_a_single_review(self):
        initial = (await self.request({"action": "preview"})).json()
        self.assertEqual((await self.request({"action": "apply", "review": "fake"})).status_code, 409)
        plan = (await self.request({"action": "map", "item": 406, "version": initial["version"]})).json()
        submit = {"action": "apply", "review": plan["review"]}
        self.assertEqual((await self.request(submit)).json()["verified"], 4)
        self.assertEqual((await self.request(submit)).status_code, 409)

    async def test_changed_target_does_not_partially_apply(self):
        day = (await self.request({"action": "preview"})).json()
        token = (await self.request({"action": "map", "item": 406, "version": day["version"]})).json()["review"]
        self.assertEqual((await self.request({"action": "edit", "review": token})).status_code, 200)
        self.assertEqual((await self.request({"action": "apply", "review": token})).status_code, 409)
        self.assertEqual((await self.request({"action": "preview"})).json()["stored"], "5.25")
