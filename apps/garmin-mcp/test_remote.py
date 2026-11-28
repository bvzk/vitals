"""Synthetic-only authorization tests. Never use a real Garmin token."""
import os
import time
import unittest
from unittest.mock import patch

import httpx
from remote import IntrospectionVerifier, build_server


ENV = {
    "MCP_ISSUER_URL": "https://auth.example.test/",
    "MCP_RESOURCE_URL": "https://vitals.example.test/mcp",
    "MCP_INTROSPECTION_URL": "https://auth.example.test/introspect",
    "MCP_INTROSPECTION_CLIENT_ID": "test-client",
    "MCP_INTROSPECTION_CLIENT_SECRET": "synthetic-only",
    "MCP_ALLOWED_SUBJECT": "owner-123",
}


def valid_claims():
    return {
        "active": True,
        "sub": "owner-123",
        "client_id": "test-client",
        "aud": ["https://vitals.example.test/mcp"],
        "scope": "health:read",
        "exp": int(time.time()) + 3600,
    }


class VerifierTests(unittest.IsolatedAsyncioTestCase):
    async def verify(self, claims, status=200):
        real_client = httpx.AsyncClient

        def handle(request):
            self.assertEqual(request.url.path, "/introspect")
            self.assertEqual(request.method, "POST")
            self.assertIn("token=synthetic-token", request.content.decode())
            return httpx.Response(status, json=claims)

        def client_factory(*args, **kwargs):
            return real_client(*args, transport=httpx.MockTransport(handle), **kwargs)

        with patch.dict(os.environ, ENV), patch(
            "remote.httpx.AsyncClient", side_effect=client_factory
        ):
            return await IntrospectionVerifier().verify_token("synthetic-token")

    async def test_valid_owner_token(self):
        verified = await self.verify(valid_claims())
        self.assertIsNotNone(verified)
        self.assertIn("health:read", verified.scopes)

    async def test_inactive_token(self):
        claims = valid_claims()
        claims["active"] = False
        self.assertIsNone(await self.verify(claims))

    async def test_expired_token(self):
        claims = valid_claims()
        claims["exp"] = int(time.time()) - 5
        self.assertIsNone(await self.verify(claims))

    async def test_wrong_subject(self):
        claims = valid_claims()
        claims["sub"] = "someone-else"
        self.assertIsNone(await self.verify(claims))

    async def test_wrong_audience(self):
        claims = valid_claims()
        claims["aud"] = ["https://unrelated.example.test"]
        self.assertIsNone(await self.verify(claims))

    async def test_missing_scope(self):
        claims = valid_claims()
        claims["scope"] = "profile:read"
        self.assertIsNone(await self.verify(claims))

    async def test_introspection_error_fails_closed(self):
        self.assertIsNone(await self.verify({"error": "unavailable"}, status=503))

    async def test_malformed_response_fails_closed(self):
        self.assertIsNone(await self.verify(["unexpected", "format"]))


class ConfigTests(unittest.TestCase):
    def test_missing_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Missing required configuration"):
                build_server()

    def test_http_configuration_rejected(self):
        env = {**ENV, "MCP_ISSUER_URL": "http://auth.example.test"}
        with patch.dict(os.environ, env):
            with self.assertRaisesRegex(RuntimeError, "HTTPS required"):
                build_server()

    def test_well_formed_server_constructs(self):
        with patch.dict(os.environ, ENV):
            self.assertIsNotNone(build_server())


if __name__ == "__main__":
    unittest.main()
