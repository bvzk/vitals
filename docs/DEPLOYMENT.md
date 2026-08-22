# Production deployment

## Cloudflare DNS

Create `A` record `vitals` → `89.167.7.40`. Keep it DNS-only during certificate issuance, then enable the proxy. Set SSL/TLS mode to **Full (strict)**.

## Server layout

```text
/srv/vitals/
  current -> releases/<git-sha>
  releases/
  shared/.env
```

The application binds only to `127.0.0.1:3010`; Nginx is the public entrypoint.

## TLS

After DNS resolves, run `sudo certbot --nginx -d vitals.bvzk.io`, then enable the Cloudflare proxy.

Every push to `main` uploads an immutable release, builds it on the server, starts Compose, health-checks it, and retains the three newest releases.
