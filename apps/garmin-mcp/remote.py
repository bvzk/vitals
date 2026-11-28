"""Remote transport using an external OAuth issuer and RFC 7662 introspection."""
import os
import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from server import get_hrv, get_sleep

class IntrospectionVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    os.environ["MCP_INTROSPECTION_URL"],
                    data={"token": token},
                    auth=(os.environ["MCP_INTROSPECTION_CLIENT_ID"],
                          os.environ["MCP_INTROSPECTION_CLIENT_SECRET"]))
                response.raise_for_status()
                claims = response.json()
            if not isinstance(claims, dict):
                return None
            import time
            audience = claims.get("aud", [])
            if isinstance(audience, str):
                audience = [audience]
            scopes = claims.get("scope", "").split()
            expiry = claims.get("exp")
            if (claims.get("active") is not True
                or os.environ["MCP_RESOURCE_URL"] not in audience
                or "health:read" not in scopes
                or not isinstance(expiry, (int, float))
                or expiry <= time.time()
                or claims.get("sub") != os.environ["MCP_ALLOWED_SUBJECT"]):
                return None
            return AccessToken(token=token, client_id=claims.get("client_id", ""),
                               scopes=scopes, expires_at=int(expiry))
        except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
            return None

def build_server():
    for key in ("MCP_ISSUER_URL", "MCP_RESOURCE_URL", "MCP_INTROSPECTION_URL",
                "MCP_INTROSPECTION_CLIENT_ID", "MCP_INTROSPECTION_CLIENT_SECRET",
                "MCP_ALLOWED_SUBJECT"):
        if not os.environ.get(key):
            raise RuntimeError("Missing required configuration: " + key)
    for key in ("MCP_ISSUER_URL", "MCP_RESOURCE_URL", "MCP_INTROSPECTION_URL"):
        if not os.environ[key].startswith("https://"):
            raise RuntimeError("HTTPS required: " + key)
    app = FastMCP("Vitals Garmin", host="0.0.0.0", port=8000,
                  stateless_http=True,
                  token_verifier=IntrospectionVerifier(),
                  auth=AuthSettings(issuer_url=os.environ["MCP_ISSUER_URL"],
                                    resource_server_url=os.environ["MCP_RESOURCE_URL"],
                                    required_scopes=["health:read"],
                                    # Audience is strictly validated in IntrospectionVerifier.
                                    validate_token_resource=False))
    app.tool()(get_hrv)
    app.tool()(get_sleep)
    return app

if __name__ == "__main__":
    build_server().run(transport="streamable-http")
