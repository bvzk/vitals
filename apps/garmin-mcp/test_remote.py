"""Generated RSA keys and synthetic health records only."""

import json
import os
import time
import unittest
from unittest.mock import AsyncMock, patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from remote import JWTVerifier, build_server

ENV = {
    "MCP_ISSUER_URL": "https://auth.example.test/",
    "MCP_RESOURCE_URL": "https://vitals.example.test/mcp",
    "MCP_ALLOWED_SUBJECT": "owner-123",
    "MCP_ALLOWED_CLIENT_IDS": "chatgpt-test",
}


class VerifierTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(cls.key.public_key()))
        cls.jwk.update(kid="key-1", use="sig", alg="RS256")

    def token(self, **overrides):
        claims = {
            "iss": ENV["MCP_ISSUER_URL"],
            "aud": ENV["MCP_RESOURCE_URL"],
            "sub": "owner-123",
            "azp": "chatgpt-test",
            "scope": "health:read",
            "exp": int(time.time()) + 300,
            "iat": int(time.time()),
        }
        claims.update(overrides)
        return jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": "key-1"})

    def verifier(self):
        return JWTVerifier(
            ENV["MCP_ISSUER_URL"],
            ENV["MCP_RESOURCE_URL"],
            ENV["MCP_ALLOWED_SUBJECT"],
            ENV["MCP_ALLOWED_CLIENT_IDS"],
        )

    async def verify(self, token):
        verifier = self.verifier()
        verifier._keys = {"key-1": self.key.public_key()}
        verifier._updated = time.monotonic()
        return await verifier.verify_token(token)

    async def test_owner_token(self):
        result = await self.verify(self.token())
        self.assertEqual(result.subject, "owner-123")
        self.assertEqual(result.resource, ENV["MCP_RESOURCE_URL"])

    async def test_rejected_claims(self):
        for overrides in [
            {"sub": "other"},
            {"azp": "other"},
            {"iss": "https://evil.test/"},
            {"aud": "https://unrelated.test"},
            {"scope": "profile"},
            {"exp": int(time.time()) - 1},
            {"iat": int(time.time()) + 60},
            {"nbf": int(time.time()) + 60},
            {"exp": None},
            {"scope": []},
            {"exp": True},
            {"exp": "9999999999"},
        ]:
            with self.subTest(overrides=overrides):
                self.assertIsNone(await self.verify(self.token(**overrides)))

    async def test_invalid_signature(self):
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        token = jwt.encode(
            jwt.decode(self.token(), options={"verify_signature": False}),
            other,
            algorithm="RS256",
            headers={"kid": "key-1"},
        )
        self.assertIsNone(await self.verify(token))

    async def test_malformed_and_algorithm_confusion(self):
        for token in [
            "bad",
            "x" * 20000,
            jwt.encode(
                {"sub": "owner-123"},
                "synthetic-key-with-at-least-32-bytes",
                algorithm="HS256",
            ),
        ]:
            self.assertIsNone(await self.verify(token))

    async def test_jwks_cached_and_unknown_kid_throttled(self):
        verifier = self.verifier()
        real_client = httpx.AsyncClient
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(
                str(request.url), "https://auth.example.test/.well-known/jwks.json"
            )
            self.assertNotIn("authorization", request.headers)
            return httpx.Response(200, json={"keys": [self.jwk]})

        with patch(
            "remote.httpx.AsyncClient",
            side_effect=lambda **kw: real_client(
                transport=httpx.MockTransport(handle), **kw
            ),
        ):
            self.assertIsNotNone(await verifier.verify_token(self.token()))
            self.assertIsNotNone(await verifier.verify_token(self.token()))
            self.assertIsNone(await verifier._key("unknown"))
        self.assertEqual(len(calls), 1)

    async def test_jwks_outage_fails_closed(self):
        verifier = self.verifier()
        real_client = httpx.AsyncClient
        with patch(
            "remote.httpx.AsyncClient",
            side_effect=lambda **kw: real_client(
                transport=httpx.MockTransport(lambda r: httpx.Response(503)), **kw
            ),
        ):
            self.assertIsNone(await verifier.verify_token(self.token()))

    async def test_missing_required_claims(self):
        for claim in ["exp", "iat", "iss", "aud", "sub"]:
            payload = jwt.decode(self.token(), options={"verify_signature": False})
            del payload[claim]
            token = jwt.encode(
                payload, self.key, algorithm="RS256", headers={"kid": "key-1"}
            )
            self.assertIsNone(await self.verify(token))

    async def test_http_authorization_and_tool_execution(self):
        with patch.dict(os.environ, ENV):
            server = build_server()
        app = server.streamable_http_app()
        async with server.session_manager.run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="https://vitals.example.test",
            ) as client:
                metadata = await client.get("/.well-known/oauth-protected-resource/mcp")
                self.assertEqual(metadata.status_code, 200)
                self.assertEqual(metadata.json()["resource"], ENV["MCP_RESOURCE_URL"])
                self.assertEqual(
                    metadata.json()["authorization_servers"], [ENV["MCP_ISSUER_URL"]]
                )
                headers = {
                    "Accept": "application/json, text/event-stream",
                    "MCP-Protocol-Version": "2025-11-25",
                }
                call = {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "get_health_data",
                        "arguments": {"metric": "steps", "start_date": "2026-01-01"},
                    },
                }
                with (
                    patch(
                        "remote.JWTVerifier._key",
                        new_callable=AsyncMock,
                        return_value=self.key.public_key(),
                    ),
                    patch(
                        "server.run_cli",
                        new_callable=AsyncMock,
                        return_value=[
                            {"totalSteps": 100, "calendarDate": "2026-01-01"}
                        ],
                    ) as upstream,
                ):
                    for token in [
                        None,
                        "invalid",
                        self.token(sub="other"),
                        self.token(scope="profile"),
                        self.token(exp=1),
                    ]:
                        h = {
                            **headers,
                            **({"Authorization": "Bearer " + token} if token else {}),
                        }
                        response = await client.post("/mcp", headers=h, json=call)
                        self.assertEqual(response.status_code, 401)
                        self.assertIn(
                            "resource_metadata", response.headers["www-authenticate"]
                        )
                    upstream.assert_not_called()
                    authorized = {**headers, "Authorization": "Bearer " + self.token()}
                    response = await client.post(
                        "/mcp",
                        headers=authorized,
                        json={
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {
                                "protocolVersion": "2025-11-25",
                                "capabilities": {},
                                "clientInfo": {"name": "test", "version": "1"},
                            },
                        },
                    )
                    self.assertEqual(response.status_code, 200)
                    response = await client.post(
                        "/mcp",
                        headers=authorized,
                        json={"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
                    )
                    self.assertTrue(
                        all(
                            t["annotations"]["readOnlyHint"]
                            for t in response.json()["result"]["tools"]
                        )
                    )
                    response = await client.post("/mcp", headers=authorized, json=call)
                    self.assertEqual(response.status_code, 200)
                    self.assertFalse(response.json()["result"].get("isError", False))
                    upstream.assert_awaited_once()
                    response = await client.post(
                        "/mcp", headers={**authorized, "Host": "evil.test"}, json=call
                    )
                    self.assertEqual(response.status_code, 421)
                    response = await client.post(
                        "/mcp",
                        headers={**authorized, "Origin": "https://evil.test"},
                        json=call,
                    )
                    self.assertEqual(response.status_code, 403)
                    for method in (client.get, client.delete):
                        response = await method("/mcp")
                        self.assertEqual(response.status_code, 401)

    async def test_official_mcp_http_client(self):
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client

        with patch.dict(os.environ, ENV):
            server = build_server()
        app = server.streamable_http_app()
        async with server.session_manager.run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                headers={"Authorization": "Bearer " + self.token()},
            ) as client:
                with (
                    patch(
                        "remote.JWTVerifier._key",
                        new_callable=AsyncMock,
                        return_value=self.key.public_key(),
                    ),
                    patch(
                        "server.run_cli",
                        new_callable=AsyncMock,
                        return_value=[{"totalSteps": 100}],
                    ),
                ):
                    async with streamable_http_client(
                        "https://vitals.example.test/mcp", http_client=client
                    ) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            await session.initialize()
                            tools = await session.list_tools()
                            self.assertEqual(len(tools.tools), 7)
                            result = await session.call_tool(
                                "get_health_data",
                                {"metric": "steps", "start_date": "2026-01-01"},
                            )
                            self.assertFalse(result.isError)
                            self.assertEqual(
                                json.loads(result.content[0].text)["records"][0][
                                    "totalSteps"
                                ],
                                100,
                            )


class ConfigTests(unittest.TestCase):
    def test_missing_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Missing required configuration"):
                build_server()

    def test_invalid_urls(self):
        for key, value in [
            ("MCP_ISSUER_URL", "http://auth.example.test/"),
            ("MCP_ISSUER_URL", "https://user:pass@auth.example.test/"),
            ("MCP_RESOURCE_URL", "https://vitals.example.test/mcp?bad=1"),
            ("MCP_RESOURCE_URL", "https://vitals.example.test/other"),
        ]:
            with patch.dict(os.environ, {**ENV, key: value}):
                with self.assertRaises(RuntimeError):
                    build_server()


if __name__ == "__main__":
    unittest.main()
