# ACOMPAS

**AI conversational assistant for pancreatic cancer patients.**

ACOMPAS helps pancreatic cancer patients understand their clinical
documentation and prepare better for consultations with their
oncologist. It does not diagnose or replace medical judgment: it is a
support tool for understanding and preparation.

🚧 **Project under development.** Expected launch: summer 2027.
More info: [acompas-ia.es](https://www.acompas-ia.es)

*[Leer en español](README.es.md)*

---

## What is ACOMPAS

A pancreatic cancer diagnosis brings a large amount of clinical
documentation full of specialized terminology that is difficult to
understand without medical training. ACOMPAS translates that
documentation into plain language and helps patients prepare questions
for their oncology consultations.

The project is built by volunteers, on a nonprofit basis, in
collaboration with [ACANPAN](https://asociacioncancerdepancreas.org/),
the Spanish pancreatic cancer patient association.

## How it works (high level)

- **AI-assisted conversation**, with responses grounded in curated
  clinical guidelines and medical publications.
- **Privacy by design**: clinical documents are anonymized before
  being used by the system. Patient identity is never stored in the
  application's database.

You can find more context about the project at
[acompas-ia.es](https://www.acompas-ia.es).

## Project status

Currently in early development (Phase 0 / Phase 1). This repository
will be populated progressively as implementation advances.

## Development setup

ACOMPAS uses Docker as the reference development environment. The goal
is that every contributor can run the same services locally regardless
of their host operating system.

### Requirements

- Git
- Docker Desktop with WSL2 integration on Windows
- Docker Engine / Docker Compose on Linux or macOS

Python, PostgreSQL and Node.js do not need to be installed directly on
the host for the standard development workflow.

### Windows and WSL2

Windows does not include WSL or a Linux distribution by default. Docker
Desktop needs both to run the project's containers properly.

Install Ubuntu first from **PowerShell as Administrator** (requires
Windows 10 version 2004 / build 19041 or Windows 11):

```bash
wsl --install -d Ubuntu
```

Restart your computer when prompted. The first time Ubuntu opens, it
will ask you to create a Linux username and password. Then verify that
Ubuntu is running on WSL version 2:

```bash
wsl -l -v
```

The VERSION column must show 2. If it shows 1, switch it with:

```bash
wsl --set-version Ubuntu 2
```

If WSL2 fails to start, make sure hardware
virtualization is enabled in your BIOS/UEFI.

Next, tell Docker Desktop to connect with your Linux environment. Open
Docker Desktop > Settings > Resources > WSL integration, enable the
toggle for Ubuntu, and click Apply & restart.

With Docker Desktop open, verify from your Ubuntu terminal that Docker
responds without errors:

```bash
docker ps
```

Always store the repository inside the Linux file system (for example,~/acompas),
never on the Windows drive (/mnt/c/...). Accessing files across the Windows-Linux
boundary significantly slows down Docker and causes file permission issues.

To keep Linux line breaks (LF) and avoid conversion issues to the Windows format
(CRLF), set up Git on Ubuntu:

```bash
git config --global core.autocrlf input
```

### SSH keys

Cloning uses SSH, and **each person uses their own key**, registered in their
GitHub account. The organization key (`ACOMPAS-IA`) is reserved for the
deploying machine, not for laptops (decision #211).

Before cloning, check which account GitHub sees:

```bash
ssh -T git@github.com
```

The expected greeting contains **your** username:

```
Hi <user>! You've successfully authenticated, but GitHub does not provide shell access.
```

If the greeting shows a different account, the key your machine offers is not
yours: register yours at <https://github.com/settings/keys>. If you get
`Permission denied (publickey)`, the key is either not loaded or not registered:

- `ssh-add -l` lists the keys loaded in the agent. If yours is missing, load it
  with `ssh-add ~/.ssh/id_ed25519` (or the path to your key).
- Check that the key appears in your GitHub account's keys.

If you prefer not to use SSH and have the GitHub CLI (`gh`), clone over HTTPS
and let it authenticate:

```bash
gh auth login --hostname github.com --git-protocol https
gh auth setup-git
```

### First setup

Clone the repository and enter the project directory:

```bash
git clone git@github.com:ACOMPAS-IA/acompas.git
cd acompas
```

Create the local environment file and keep it private:

```bash
cp .env.example .env
chmod 600 .env
```

Start the development environment:

```bash
docker compose up -d --build
```

Check the running services:

```bash
docker compose ps
```

The backend health endpoint should return:

```json
{"status":"ok"}
```

It can be checked with:

```bash
curl http://localhost:8000/health
```

### Database and audit roles

The schema tests need PostgreSQL with pgvector and the five audit roles. With
the development environment running, the roles are created in the backend
container before migrating. The step is idempotent, and the tests need no
passwords: they apply each role with `SET ROLE`.

```bash
docker compose exec backend python -m app.db.audit_roles
docker compose exec backend alembic upgrade head
docker compose exec backend pytest tests/db
```

`scripts/apply-audit-roles.sh` runs the same definition on a host that has the
`DATABASE_URL` of `.env`; it is what the CI runs before `alembic upgrade`. The
development passwords in `.env.example` give the roles `LOGIN` when a local
`psql` session or the purge job needs them; without them the roles are created
without `LOGIN`. Without `DATABASE_URL` the schema tests are skipped.

### Frontend

The React frontend is served at <http://localhost:5173> (or the port in
`FRONTEND_PORT`) and reloads automatically when files in `frontend/`
change.

Before the first `docker compose up`, create the folder where the
container mounts `node_modules`, so that it belongs to your user:

```bash
mkdir frontend/node_modules
```

If Docker already created it as `root`, remove it and create it again:

```bash
sudo rm -rf frontend/node_modules
mkdir frontend/node_modules
```

Its checks run inside the container:

```bash
docker compose exec frontend npm run lint
docker compose exec frontend npm run typecheck
docker compose exec frontend npm test
```

`node_modules` lives in a container volume. After changing the
frontend dependencies, rebuild the service and renew that volume:

```bash
docker compose up -d --build -V frontend
```

### Keycloak

`docker compose up -d` also starts Keycloak in development mode. Its
port is only published on `127.0.0.1`.

- Administration console: <http://localhost:8080> (or the port set in
  `KEYCLOAK_PORT`).
- Initial administrator credentials: `KEYCLOAK_BOOTSTRAP_ADMIN_USER` and
  `KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD` from `.env`. They are for
  development only and are applied when the Keycloak volume is created;
  if you change them later, remove the volume.
- The ACOMPAS realm is `acompas` (visible name `ACOMPAS`). Its OIDC
  discovery document is at
  <http://localhost:8080/realms/acompas/.well-known/openid-configuration>
  (or the port set in `KEYCLOAK_PORT`). Its roles, 2FA, password policy,
  brute-force protection and reimport procedure are documented in
  `infra/keycloak/README.md`.

Once `docker compose ps` shows `keycloak` as `healthy`, apply the
post-import configuration after a clean import and check that Keycloak
responds with:

```bash
scripts/apply-realm-config.sh   # required after a clean import
scripts/check-keycloak.sh
scripts/check-realm.sh
```

The first script is idempotent: it applies the user profile (email editing
restricted to the administrator) and removes `offline_access` from the
effective default role. A clean reimport deletes both changes and the step
must be repeated. The second script checks the `master` realm; the third
checks the `acompas` realm, including its effective default role. If you
change `KEYCLOAK_PORT` in `.env`, the scripts read it from there.

Keycloak data is stored in the `acompas_keycloak_data` volume and is preserved
across restarts. To start from scratch:

```bash
docker compose rm -sf keycloak
docker volume rm acompas_keycloak_data
```

The volume prefix is the project directory name (`acompas` by
default). After recreating the volume, run `scripts/apply-realm-config.sh`
before `scripts/check-realm.sh`; the user profile and the removal of
`offline_access` from the effective default role are not part of the imported
JSON and a clean reimport deletes both changes.

JSON realms placed in `infra/keycloak/import/` are imported on startup.
The ACOMPAS realm is defined in
`infra/keycloak/import/acompas-realm.json`.

Keycloak restarts on its own every time Docker starts
(`restart: unless-stopped`) and holds its port even when you are not
working on ACOMPAS. To stop it without deleting its data:

```bash
docker compose stop keycloak
```

`docker compose up -d --build backend` does not start it;
`docker compose up -d` does.

### Pilot whitelist (ACO-015)

The pilot only admits authenticated users whose email is on the whitelist.
Set it in your unversioned `.env`, comma-separated; never commit real
addresses:

```bash
EMAILS_AUTORIZADOS=paciente@example.com,otro@example.com
```

`docker-compose.yml` passes the variable to `backend`. The list is read on
every request, trimmed and lowercased, and compared exactly: there are no
wildcards or domain patterns, and `*` is a literal character. If the variable
is missing or empty, the backend still starts but rejects every protected
request with 403 `{"detail": "forbidden"}`; it never allows everyone.

After changing the list, recreate the service so Compose reads `.env` again;
a `restart` is not enough:

```bash
docker compose up -d backend
```

At startup the backend logs only the number of authorized addresses, never
their values. A rejected request logs neither the email nor the `sub`.

The manual check uses local, unversioned users only: `paciente@example.com`
on the list and `paciente-sintetico@example.com` outside it, both with role
`paciente` and TOTP and without `offline_access`. `scripts/check-realm.sh`
must confirm that only the administrator can edit a user's email; if it
fails, run `scripts/apply-realm-config.sh` and repeat it. Once the users
exist, check by hand that the authorized user cannot edit their email in the
account console and that an `offline_access` request against a client that
offers the scope returns no offline token.

### Claude API (LLM gateway)

The backend only calls Claude API through `backend/app/services/llm_gateway/`.
The application starts without these variables; only calls to the gateway fail.

To enable them, fill in your local `.env` (the key is never committed):

- `ANTHROPIC_API_KEY`: your Anthropic API key.
- `LLM_MODEL`: the Claude model. The project has not chosen it yet (pending ADR).
- Optional: `LLM_MAX_OUTPUT_TOKENS` (4096), `LLM_TIMEOUT_SECONDS` (60) and
  `LLM_MAX_RETRIES` (2).

Only `ANTHROPIC_API_KEY` is allowed among the `ANTHROPIC_*` variables. The
gateway rejects any other one with `not_configured` and logs only its name.

Then recreate the backend so it receives them:

```bash
docker compose up -d backend
```

### API key rotation

The key is managed manually (ADR-015). The owner of the project key is
responsible for rotation. To rotate the key or handle an incident:

1. Revoke the key in the Anthropic console.
2. Create a new key with the owner, account and spending limit defined.
3. Update `ANTHROPIC_API_KEY` in your local `.env` and keep the file private
   (`chmod 600 .env`). Never commit it.
4. Recreate the backend: `docker compose up -d backend`.
5. Check `/health` and make a gateway call.
6. Review `docker compose logs backend` and run `scripts/check-secrets.sh` to
   check the logs and commits.

Personal keys are for development only and the demo uses the project key
(ADR-015 §2). Automatic rotation is out of scope for Sprint 1.

### Anonymization thresholds

The anonymization service reads two thresholds from the environment on every
call:

- `ANONYMIZATION_FINDING_THRESHOLD` (0.35): a detection below it is discarded
  as noise and is not anonymized.
- `ANONYMIZATION_DOCUMENT_THRESHOLD` (0.85): if the document confidence is
  below it, the document is retained and no anonymized text is returned.

Both must be numbers between 0 and 1, and the finding threshold cannot exceed
the document threshold; an invalid value prevents processing. They are
calibrated with the synthetic corpus of ACO-051, so no test fixes their value.
In Docker, update `.env` and recreate the backend to change them.

### Stopping the environment

To stop the services:

```bash
docker compose down
```

The local PostgreSQL data volume is preserved unless it is explicitly
removed.

### Development workflow

Changes should be developed on feature branches and submitted through
Pull Requests. Direct pushes to `main` are not part of the normal
workflow.

Example:

```bash
git switch -c feature/ACO-XXX-short-description
```

Before opening a Pull Request, make sure the relevant tests pass and
the Docker environment starts correctly.

## Team

- **Miguel Martínez** — Founder and project lead.
- **Javier Pérez** — Technical advisor and team support.
- **Luis del Olmo** — AI and natural language processing.
- **Candela Prieto** — Information retrieval and RAG.

We are looking to grow our team of technical volunteers, especially in
backend and frontend. If you are interested in contributing, please
contact us at info@acompas-ia.es.

## Collaboration

ACOMPAS is developed in collaboration with **ACANPAN**, which
contributes clinical context, access to patients, and product
validation.

## Contact

📧 [info@acompas-ia.es](mailto:info@acompas-ia.es)

## License

This project is licensed under [AGPL-3.0, version 3](LICENSE) (`AGPL-3.0-only`).

Copyright (C) 2026 Miguel Martínez Conejo and contributors. See [NOTICE](NOTICE).
