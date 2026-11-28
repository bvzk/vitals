# Remote Garmin MCP rollout

Local stdio HRV and sleep calls have been verified by the owner. The Docker image currently runs stdio only; it deliberately exposes no HTTP port.

Before enabling remote access:
1. Verify the intended ChatGPT client supports the selected OAuth flow and Streamable HTTP.
2. Implement authenticated MCP resource-server transport, with token audience, expiry and scope validation. Reject unauthenticated requests before executing tools.
3. Add tests for missing, invalid and expired credentials and successful authorized calls.
4. Bind the container port to loopback only and configure the existing TLS Nginx virtual host. Disable proxy buffering for streaming.
5. Store Garmin credentials only in server-side secrets; never in GitHub or image layers.
6. Verify dashboard access and MCP access separately, then deploy after review.

Do not expose an anonymous MCP endpoint or merge solely to test production deployment. The main branch triggers production CI/CD.
