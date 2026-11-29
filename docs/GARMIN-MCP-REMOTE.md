# Remote Garmin MCP

## Deployment state

PR #3 was merged and deployed on November 28, 2026 at `afd73a754739d7d05e0a305f3594530ef810bba4`. Production serves the dashboard and authenticated Garmin MCP on the existing VPS. Current and historical reads through the ChatGPT connection have succeeded. New merges and code deployments still require the owner's approval.

Auth0 setup is complete for the personal Google identity. The API identifier is `https://vitals.bvzk.io/mcp`, signing is RS256, RBAC is enabled, and only the owner has `health:read`. ChatGPT uses the Vitals MCP regular web application through User-Defined OAuth Client registration and `client_secret_post`, which avoids the Enterprise-only private-key authentication used by the previous CIMD client. Its delegated grant has only `health:read`; client and anonymous grants are absent. The old CIMD grant has been revoked. API machine-to-machine access is disabled. Access tokens expire after 900 seconds, and offline refresh is enabled. The tenant publishes S256 PKCE, CIMD and issuer identification metadata. Resource parameter compatibility is enabled. Open dynamic registration remains disabled.

Local tests and official MCP client transport verification use synthetic JWTs. Live Garmin reads have verified the requested metric categories, including historical activities and VO2 Max. On November 29, the owner's own Google OAuth client replaced Auth0 development keys, a fresh Google login returned the same owner identity, and authenticated ChatGPT tool calls returned current steps and historical HRV records. Anonymous HTTP requests returned `401`. The replacement connection was verified again after removing old CIMD access. See [the OAuth lifetime audit](GARMIN-OAUTH-LIFETIME.md) for the completed cutover and remaining Google publication steps.

## Authentication decisions

Use Auth0 rather than implementing an authorization server inside Vitals. The existing tenant already supports the required discovery and PKCE flow. RS256 JWT verification uses the issuer's fixed HTTPS JWKS endpoint. This replaces RFC 7662 introspection and removes the need for an introspection URL, client secret or network round trip on each request.

Every MCP request must have a valid signature, exact issuer, audience `https://vitals.bvzk.io/mcp`, expiry, issued-at time, exact owner `sub`, an approved ChatGPT `azp`, and `health:read`. The configured client allowlist contains only the replacement Auth0 client ID `T3vGIsd54ycSIDVClnV7TGXYob1FgZK6`. The previous CIMD internal ID and external URL are no longer accepted. The verifier returns the validated resource to the MCP SDK for a second resource check.

JWKS cache lifetime is five minutes. An unknown key can trigger a refresh, with a minimum 30 seconds between refresh attempts. A rotation may briefly reject tokens until that interval passes. Expired cache entries fail closed during an issuer outage. JWT revocation is not immediate; a previously issued access token can remain valid for its remaining 15-minute lifetime. Remove access at once by stopping the MCP container or changing the configured owner/client and restarting it.

Protected resource metadata is public and contains no health data. MCP methods, tool discovery and tool execution all require authentication. Host/origin checks remain enabled behind Nginx. Tool annotations declare reads, and the command allowlist contains no Garmin writes, arbitrary URLs or token-management commands. CLI errors are redacted, calls are serialized to protect the SDK cache, and timeouts/cancellation reap subprocesses.

Official requirements were checked against [OpenAI authentication documentation](https://developers.openai.com/plugins/build/auth), [Auth0 CIMD registration](https://auth0.com/blog/registering-mcp-clients-with-cimd-in-auth0/) and [Auth0 resource parameter compatibility](https://support.auth0.com/center/s/article/mcp-audience-error-with-auth0). Auth0 must publish `client_id_metadata_document_supported: true`, `authorization_response_iss_parameter_supported: true` and S256. ChatGPT's current stable CIMD is `https://chatgpt.com/oauth/client.json` and callback is `https://chatgpt.com/connector_platform_oauth_redirect` when issuer identification is enabled. Always compare these with the exact values shown in ChatGPT's app configuration before connecting.

## Production files

The owner has approved staging the Garmin key over SSH on the existing VPS. Neither shared file is part of a release archive or Docker image:

```text
/srv/vitals/shared/garmin-api-key   # UID/GID 10001, mode 0400
/srv/vitals/shared/garmin-mcp.env   # existing deployment user/group, mode 0600
```

The environment file contains the four variables in `apps/garmin-mcp/.env.example`. Use the exact Auth0 user ID, not an email. `MCP_ALLOWED_CLIENT_IDS` contains only the replacement client ID listed above. Never paste access tokens, key contents or the environment file into logs, pull requests or chat.

Compose mounts the key read-only at `/run/secrets/garmin_api_key`. The SDK bearer cache lives in the container's private `/tmp` tmpfs and refreshes using the key after restarts. No health records persist. The container runs as UID 10001, with a read-only root filesystem, dropped capabilities, process/memory limits and loopback port `127.0.0.1:8010`. The Mac is not part of this runtime.

When `/srv/vitals/shared/garmin-mcp.env` exists, the deployment workflow adds `docker-compose.garmin.yml`, builds the service, checks resource metadata and asserts an anonymous POST returns `401` before moving `current`. Without the file, the original dashboard deployment remains available.

## Approved rollout

Do not execute these production steps until the owner approves merging and deploying the follow-up PR.

1. Merge the reviewed PR into `main`. This triggers the existing VPS deployment. Watch both CI and the deployment workflow. Do not dispatch an additional deployment concurrently.
2. Confirm the MCP service is healthy and anonymous POST returns `401` on loopback. Check dashboard `/` and API operation independently. Use `docker compose -f docker-compose.yml -f docker-compose.garmin.yml ps` in `/srv/vitals/current`.
3. Back up `/etc/nginx/sites-available/vitals.bvzk.io`. Copy `deploy/nginx/garmin-mcp.locations.conf` from the approved release to `/etc/nginx/snippets/vitals-garmin-mcp.conf`.
4. Add `include /etc/nginx/snippets/vitals-garmin-mcp.conf;` inside the existing **HTTPS** server block for `vitals.bvzk.io`. Keep Certbot's certificate paths, renewal configuration, HTTP redirect and dashboard location unchanged. The repository's original Nginx file is a bootstrap HTTP template; do not replace the active Certbot configuration with it.
5. Run `nginx -t`, then reload Nginx only if valid. Restore the backup if validation fails. HTTPS and Cloudflare Full strict mode already exist. Bypass Cloudflare caching for `/mcp` and the protected resource metadata route if account rules override the supplied no-store headers. These routes must not require an interactive Cloudflare challenge.
6. Verify public metadata identifies `/mcp`, and an anonymous `POST https://vitals.bvzk.io/mcp` returns `401` with `WWW-Authenticate` pointing to `/.well-known/oauth-protected-resource/mcp`. Verify dashboard `/` still works. Check a valid owner token succeeds and a different user's token fails before any Garmin call.
7. Connect ChatGPT and run a current-day read and an older date-range read. Confirm the request reaches the VPS container, then verify it remains usable with the local MCP process stopped. Complete the Mac-offline check before claiming unattended production access works.

## Connect ChatGPT

Use the personal ChatGPT account. Open its custom MCP app configuration and create an app with URL `https://vitals.bvzk.io/mcp` and OAuth authentication. In advanced settings select User-Defined OAuth Client and `client_secret_post`. The owner must enter the Client ID and Client Secret from the Auth0 Vitals MCP application directly in ChatGPT. Do not use the Google OAuth client credentials here. The Garmin key never belongs in ChatGPT.

Verify the callback is `https://chatgpt.com/connector_platform_oauth_redirect` and matches the Auth0 application allowlist exactly. Base scopes are `health:read offline_access`; OIDC scopes are limited to `openid profile email offline_access`. Sign in with the owner's personal Google identity. Auth0's RBAC and MCP's exact subject check reject other identities. The Google OAuth client stays upstream of Auth0 and is not the MCP client.

Test prompts:

- "Read my Garmin steps, resting heart rate, HRV and sleep for today."
- "Compare my mean nightly HRV for the past seven complete days with the preceding seven days. Show measurement counts."
- "List my Garmin activities for last month, following pagination until complete."

If linking fails, inspect HTTP status, discovery fields and issuer/client configuration without recording tokens or health payloads. `401` means authentication or identity validation failed; `403` can indicate an invalid Origin. `421` indicates the proxy sent an unexpected Host. A valid empty Garmin response means no returned data, not an auth failure. After `invalid_client`, compare the imported CIMD and its key metadata and use Auth0's Refresh Application operation if needed.

## Rollback

For immediate isolation, remove the Nginx MCP include, run `nginx -t` and reload. The dashboard stays available. Stop only the MCP service with `docker compose -f docker-compose.yml -f docker-compose.garmin.yml stop garmin-mcp`. Do not use `down -v`; that would affect Vitals database storage.

For a failed release, select a retained release under `/srv/vitals/releases`, rebuild and start its original Compose configuration, then repoint `/srv/vitals/current`. If that release supports MCP, use both Compose files. Disable public MCP routing before reverting to a release without the service. Current deployments retain three releases. Roll back application code without deleting the shared Garmin key or database volume.

To disable automatic MCP activation on future deploys, move the shared MCP environment file to a protected backup outside its configured path. Re-enabling or deploying a different release requires the owner's approval. Revoke the Garmin Personal API key in Garmin Connect if compromised, and replace the VPS secret without committing it. Revoke ChatGPT's Auth0 grant to stop refresh; stop the service to reject outstanding JWTs immediately.
