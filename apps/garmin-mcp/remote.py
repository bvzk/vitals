"""Authenticated Streamable HTTP resource server. No tokens or health data are logged."""

import asyncio
import os
import time
from urllib.parse import urlsplit

import httpx
import jwt
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from server import register_tools


def https_url(value: str, name: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError("Valid HTTPS URL required: " + name)
    return value


class JWTVerifier(TokenVerifier):
    """Validate only RS256 tokens against the configured issuer's cached public keys."""

    def __init__(self, issuer: str, resource: str, subject: str, client_ids: str):
        self.issuer, self.resource = issuer, resource
        self.subject = subject
        self.client_ids = {
            value.strip() for value in client_ids.split(",") if value.strip()
        }
        self._keys = {}
        self._updated = 0.0
        self._attempted = float("-inf")
        self._lock = asyncio.Lock()

    async def _key(self, kid: str):
        async with self._lock:
            now = time.monotonic()
            if now - self._updated >= 300 or kid not in self._keys:
                # Bound retries during outages and unknown-kid attacks. Rotation retries after 30s.
                if now - self._attempted >= 30:
                    self._attempted = now
                    async with httpx.AsyncClient(
                        timeout=5, follow_redirects=False
                    ) as client:
                        response = await client.get(
                            self.issuer + ".well-known/jwks.json"
                        )
                        response.raise_for_status()
                        keys = response.json()["keys"]
                    self._keys = {
                        k["kid"]: jwt.PyJWK.from_dict(k, algorithm="RS256").key
                        for k in keys
                        if k.get("kty") == "RSA"
                        and k.get("use", "sig") == "sig"
                        and k.get("alg", "RS256") == "RS256"
                    }
                    self._updated = now
            if now - self._updated >= 300:
                return None
            return self._keys.get(kid)

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            if len(token) > 16384:
                return None
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
                return None
            key = await self._key(header["kid"])
            if key is None:
                return None
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.resource,
                issuer=self.issuer,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
            scopes = claims.get("scope", "").split()
            if (
                claims["sub"] != self.subject
                or claims.get("azp") not in self.client_ids
                or "health:read" not in scopes
                or type(claims["exp"]) is not int
                or type(claims["iat"]) is not int
            ):
                return None
            return AccessToken(
                token=token,
                client_id=claims["azp"],
                scopes=scopes,
                expires_at=claims["exp"],
                resource=self.resource,
                subject=self.subject,
            )
        except (
            jwt.PyJWTError,
            httpx.HTTPError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ):
            return None


def build_server():
    for key in (
        "MCP_ISSUER_URL",
        "MCP_RESOURCE_URL",
        "MCP_ALLOWED_SUBJECT",
        "MCP_ALLOWED_CLIENT_IDS",
    ):
        if not os.environ.get(key, "").strip():
            raise RuntimeError("Missing required configuration: " + key)
    issuer = https_url(os.environ["MCP_ISSUER_URL"], "MCP_ISSUER_URL")
    resource = https_url(os.environ["MCP_RESOURCE_URL"], "MCP_RESOURCE_URL")
    if not issuer.endswith("/") or urlsplit(resource).path != "/mcp":
        raise RuntimeError("Issuer must end in / and resource path must be /mcp")
    app = FastMCP(
        "Vitals Garmin",
        host="0.0.0.0",
        port=8000,
        stateless_http=True,
        json_response=True,
        log_level="WARNING",
        max_request_body_size=65536,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[
                urlsplit(resource).netloc,
                "127.0.0.1:8000",
                "localhost:8000",
            ],
            allowed_origins=[
                "https://chatgpt.com",
                "https://" + urlsplit(resource).netloc,
            ],
        ),
        token_verifier=JWTVerifier(
            issuer,
            resource,
            os.environ["MCP_ALLOWED_SUBJECT"],
            os.environ["MCP_ALLOWED_CLIENT_IDS"],
        ),
        auth=AuthSettings(
            issuer_url=issuer,
            resource_server_url=resource,
            required_scopes=["health:read"],
            validate_token_resource=True,
        ),
    )
    register_tools(app)
    return app


if __name__ == "__main__":
    build_server().run(transport="streamable-http")
