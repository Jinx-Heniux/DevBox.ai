# DevBox.ai

An open-source application marketplace and deployment portal: find open-source apps, try them, and run your own copy. Free to use.

> **Status:** early development (milestone M0). Not deployed anywhere. See [`docs/STATUS.md`](docs/STATUS.md).

## Documentation

| File | What it holds |
|---|---|
| [`docs/INTENT.md`](docs/INTENT.md) | What we are building and why |
| [`docs/SPEC.md`](docs/SPEC.md) | Requirements and design |
| [`docs/PLAN.md`](docs/PLAN.md) | Build plan, risks and tests |
| [`docs/TECH_STACK.md`](docs/TECH_STACK.md) | Technologies and versions |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Threat model and security rules |
| [`AGENTS.md`](AGENTS.md) | Standing instructions for AI agents working on this repo |

## Local development

Requirements: Docker with Compose, [`uv`](https://docs.astral.sh/uv/), Node.js.

```bash
cp .env.example .env        # then edit .env; never commit it
docker compose up -d --wait # local PostgreSQL on 127.0.0.1:5432
```

Backend and frontend setup will be added here as they land. The full "clone to running stack" guide is completed at the end of M0 (`SPEC.md` §7.4).

## Reporting a security issue

Please do not open a public issue. A security policy with a private reporting channel is added before the first public deployment (`docs/SECURITY.md` §9).
