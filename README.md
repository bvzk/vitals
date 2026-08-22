# Vitals

Open-source, self-hosted personal health analytics. Vitals combines data from Garmin and FatSecret to answer: **How is what I'm doing affecting my body?**

> Track nothing twice.

## Current status

- Responsive Next.js daily dashboard
- Fastify API and normalized core contracts
- Drizzle/PostgreSQL schema
- Docker Compose and GitHub Actions deployment
- Demo data until Garmin and FatSecret adapters are connected

See [SPEC.md](./SPEC.md) for the complete specification.

## Local development

```bash
cp .env.example .env
npm install
npm run dev
```

Web: <http://localhost:3000>

API health: <http://localhost:4000/health>

## GitHub production secrets

| Secret | Value |
| --- | --- |
| `DEPLOY_HOST` | `89.167.7.40` |
| `DEPLOY_USER` | Restricted deployment user |
| `DEPLOY_SSH_KEY` | Dedicated private deployment key |
| `DEPLOY_HOST_KEY` | Pinned server host-key line |

Provider credentials live only in `/srv/vitals/shared/.env`, never in GitHub Actions.
