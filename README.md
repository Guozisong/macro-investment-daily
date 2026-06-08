# Macro Investment Daily

Lightweight global macro and China-focused research digest.

## Scope

This project fetches public sources, ranks macro-relevant items with AI, generates a Chinese research digest, and pushes it to Feishu/Lark. It is for information organization and research assistance only. It does not provide investment advice.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Export environment variables from `.env`, then run:

```bash
python -m macro_daily.cli
```

## Scheduling

Run daily with cron:

```cron
0 7 * * * cd /path/to/project && /path/to/project/.venv/bin/python -m macro_daily.cli
```

## Source Policy

- Prefer RSS and public APIs.
- Do not bypass login, CAPTCHA, paywalls, or explicit anti-crawling restrictions.
- Keep fetch frequency low.

## Disclaimer

Generated digests are for information organization and research assistance only and do not constitute investment advice.
