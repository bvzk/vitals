# Garmin OAuth lifetime audit

checked 29 November 2026. no credentials or health values are recorded here.

## Auth0 trial dependency

the team subscription is Free, $0, with 25,000 monthly active users. standard Google social login is included. the trial banner provides temporary access to additional features; it does not make the Free subscription expire. [Auth0 trial expiry](https://support.auth0.com/center/s/article/Question-regarding-the-Free-and-the-Trial-plan).

the imported ChatGPT CIMD client uses `private_key_jwt`. the dashboard labels this Enterprise, and [Auth0's CIMD documentation](https://auth0.com/blog/registering-mcp-clients-with-cimd-in-auth0/) explicitly requires Enterprise for confidential CIMD clients using that method. Auth for MCP itself is available on all plans. the authentication method is the dependency to remove.

## Active Free-compatible replacement

the existing Vitals MCP regular web application is active through ChatGPT's User-Defined OAuth Client registration. the connected plugin is Vitals Garmin Personal Auth0. its public client ID is `T3vGIsd54ycSIDVClnV7TGXYob1FgZK6`. its secret must be copied directly from Auth0 to ChatGPT by the owner, never through chat, source control, application logs or the VPS environment.

- token endpoint authentication is `client_secret_post`.
- the sole callback is `https://chatgpt.com/connector_platform_oauth_redirect`.
- only authorization code and refresh token grants are enabled. implicit and client credentials grants are disabled.
- Google is the enabled sign-in connection. username/password login is disabled for this application.
- the explicit Vitals API user-delegated grant is only `health:read`. machine-to-machine access remains denied by API policy and anonymous access is ungranted.
- profile scopes are narrowed to `profile` and `email`; automatic allowance of future scopes is disabled.
- the owner approved 365-day maximum refresh lifetime and 90-day idle lifetime. rotation is enabled with a 10-second overlap. ID tokens last one hour; API access tokens remain 15 minutes.

these are authentication lifetimes, not a service subscription expiry. a year still requires a fresh sign-in. 90 days without a refresh also requires a fresh sign-in. token rotation does not extend the absolute lifetime. [Auth0 refresh lifetime behavior](https://support.auth0.com/center/s/article/Clarifying-Refresh-Token-Rotation-in-Auth0).

the VPS allowlist now accepts only the replacement client. the exact owner subject, issuer, audience, RS256 signature and `health:read` checks are unchanged. the old CIMD API client grant has been revoked. the original Vitals Garmin plugin and the failed Vitals Garmin Personal plugin are absent from the installed list. retain the protected environment backup for rollback; restoring old settings alone does not restore the revoked grant.

## Google OAuth

project `vitals-bvzk` uses an owner-managed Web application OAuth client, not Auth0 development keys. the redirect URI is the tenant's exact `/login/callback`. Google scopes are only `openid`, `userinfo.email` and `userinfo.profile`; Auth0 does not request Google offline access. ChatGPT's `offline_access` is an Auth0 permission and does not add a Google API scope.

the Google audience remains External / Testing. [Google explicitly exempts basic sign-in scopes](https://support.google.com/cloud/answer/15549945?hl=en) from the seven-day authorization expiry and test-user allowlist requirement. this configuration has no Google trial countdown or weekly refresh-token expiry. adding any other Google scope requires a new review of these limits.

the console currently disables Publish app until Branding is complete. the home page and `bvzk.io` authorized domain have been saved. this change prepares the public `/privacy` notice and a dashboard footer link. after the owner approves deployment, verify `/privacy` returns `200`, set the Google privacy-policy URL to `https://vitals.bvzk.io/privacy`, save Branding, and publish if the console permits it. no fake policy URL or unrelated Google policy should be used. this publication is separate from the working basic-sign-in exemption above.

## Completion checks

the owner entered Auth0 credentials and completed login. live ChatGPT calls through Vitals Garmin Personal Auth0 returned one current steps record and three historical HRV records. both calls succeeded again after removing old CIMD allowlist entries, revoking its API grant and recreating only the MCP container. anonymous MCP returned `401` and the container remained healthy. the evidence chat is https://chatgpt.com/c/6b0c06cc-ca88-83eb-bf14-b095f5f4c11a . a separate refresh-token exchange after access-token expiry has not yet been verified. do not claim an actual post-trial test before the trial ends; current evidence is the provider's published entitlements and the configured authentication method.

the VPS container was healthy with restart policy `unless-stopped` during this audit. no Mac process, local OAuth secret or tunnel is part of the serving path.
