# Garmin MCP — initial local bridge

This draft adds read-only HRV and sleep tools using the two CLI commands already verified by the project owner. It is not yet wired into the Fastify dashboard or PostgreSQL.

## Local setup
From the repository root:
```sh
python3.12 -m venv .venv-garmin
source .venv-garmin/bin/activate
pip install -r apps/garmin-mcp/requirements.txt
python apps/garmin-mcp/server.py
```
Keep the Garmin key in the existing user config file or GARMIN_PERSONAL_API_KEY. Never commit it, token caches or health data. Configure a local MCP client to run the virtual environment Python with the absolute server.py path; ensure the virtual environment bin directory is in PATH so gc-personal resolves.

## Remaining work
- Run local integration tests and verify dependency compatibility.
- Implement other metrics after verifying CLI signatures.
- Integrate normalized data with the existing Vitals provider and database.
- Implement authenticated remote transport before connecting ChatGPT web. Never expose this bridge anonymously.
- Review deployment and repository privacy before production use.
