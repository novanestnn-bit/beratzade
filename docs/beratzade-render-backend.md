# Beratzade backend production preparation

No Render or Vercel deployment is performed by these changes. Deployment needs operator approval.

## Findings and changes

- `DATABASE_URL` was ignored. Settings now prefer it over `DB_*`, normalize PostgreSQL URLs to psycopg 3, preserve SSL query options, and safely encode separate password fields with SQLAlchemy's URL object.
- `create_all()` before migrations fails on a blank PostgreSQL database: `staff_contract_kind` is declared with `create_type=False`, producing `UndefinedObject` (SQLSTATE 42704, SQLAlchemy ProgrammingError/f405). This was reproduced locally; the original Render log is still needed to establish whether its error has the same cause.
- Startup formerly logged migration failures and continued serving. It now checks connectivity, applies versioned SQL migrations, and aborts before accepting traffic on failure.
- `000_initial_schema.sql` is a frozen snapshot of 68 model tables and native enum types. It runs before historical ALTER migrations, creates missing tables and their indexes/constraints, and leaves existing tables and rows intact. Foreign key cycles are resolved after table creation. Historical migrations remain unchanged.
- Migration execution is serialized with a PostgreSQL advisory lock held on one pinned connection. Each migration and its history entry commit together; failures roll back and remain pending. Duplicate versions and missing migration files fail explicitly.
- Historical migration `20260315120000_remove_empty_orders.sql` deletes orders. The runner now refuses to run or replay it whenever existing orders are present. It remains pending for operator review; no automatic approval or migration-history rewrite bypasses this guard.
- `--check` does not create or change schema/history. `--sync-idempotent` is an explicit repair tool: failures now abort and roll back that file instead of being silently skipped. Do not automatically run repair on production; historical SQL includes data changes.
- Connection pools have configurable bounds, pre-ping, recycle and connect timeouts. SQL parameters and database URLs are not printed in startup errors. Failure logs identify migration file, statement number, exception type and SQLSTATE.
- The container uses `python -m app.start`, binds `0.0.0.0`, honours `PORT` (default 8020), and disables reload. No frontend changes are included.

## Neon settings for a later approved deployment

Use the repository backend directory as the Docker build context: Root Directory `back`, Dockerfile `./Dockerfile`. Leave the Docker Command override empty to use the image CMD, or explicitly use `python -m app.start`. No host dependency installation is needed. Render supplies `PORT`; do not hardcode a port override.

Set these as **secret environment variables on the existing Render backend service**, never in committed files or Vercel. Use Neon’s pooled connection string for normal requests and Neon’s direct connection string for migration/startup DDL. Both URLs must use `sslmode=require`; keep the URL values exactly as Neon provides them and do not paste them into chat or GitHub.

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | Neon pooled connection string (`-pooler` hostname) |
| `MIGRATION_DATABASE_URL` | Neon direct connection string (hostname without `-pooler`) |
| `DB_POOL_SIZE` | `2` |
| `DB_MAX_OVERFLOW` | `0` |
| `DB_POOL_TIMEOUT` | `15` |
| `DB_POOL_RECYCLE` | `300` |
| `DB_CONNECT_TIMEOUT` | `10` |

The direct URL is used by the versioned migration runner so its PostgreSQL advisory lock remains attached to a real server session. Runtime sessions use the pooled URL. The application normalizes both PostgreSQL URL schemes to psycopg 3 and preserves Neon’s SSL query parameters. If Neon rotates the password, update both secrets together and redeploy/restart the backend.

Keep remaining secrets in Render, never in committed files:

| Variable | Value |
| --- | --- |
| `PRODUCTION` | `true` |
| `SECRET_KEY` | Strong independently generated signing secret |
| `REFRESH_SECRET_KEY` | Different strong signing secret |
| `CORS_ORIGINS` | Exact approved frontend HTTPS origins, comma separated |
| `PUBLIC_APP_BASE_URL` | Approved frontend HTTPS URL |
| `ROOT_PATH` | Empty for a backend served directly at its Render origin; `/api` only behind a prefix-stripping proxy |
| `REDIS_URL` | Private Redis URL when enabling pub/sub and realtime services |
| `RATE_LIMIT_REDIS_URL` | Private Redis URL when shared rate limit storage is required |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | Optional; defaults 5 + 5 per process |
| `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_CONNECT_TIMEOUT` | Optional seconds; defaults 30, 1800, 10 |

Existing `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` deployments continue working when `DATABASE_URL` is unset/empty. Production refuses an implicit localhost fallback. `PRODUCTION=true` must be set explicitly and existing secret/CORS validation remains enabled.

Use `/health/db` as the database-aware Render health check. `/health` remains the lightweight liveness endpoint. Startup applies only pending migrations, under a lock, before serving requests; an optional pre-deploy `python -m app.migrate` uses the same runner. Back up and inspect the existing production schema/history before authorizing either method. An already-recorded migration is not automatically replayed to repair a partially damaged database.

## Local regression checks

Use the existing backend image and a dedicated PostgreSQL container named `beratzade-readiness-db`. The PostgreSQL tests require `READINESS_DATABASE_URL` pointing specifically to that host and database `readiness`; they create unique test databases without resetting any existing database. Do not point them at production.

Run inside the backend image:

```sh
python -m pytest -q tests/test_database_startup.py tests/test_migration_postgres.py
```

Supply `DATABASE_URL` and `READINESS_DATABASE_URL` from the isolated test setup. Coverage includes URL credentials/SSL, Render port, production create_all guard, failed startup, full migration chain, rerun with unversioned existing data, rollback, concurrent startup, and the original missing-enum failure.

## Remaining scope

The former Render Free PostgreSQL database is expired. Render documents a 14-day post-expiration upgrade grace period, after which it deletes the database; Free databases have no Render-managed backup. Recovering its contents requires restoring access during that grace period via a paid upgrade, which the owner has declined. No Render dump or full application backup was found in this repository, so historical users, orders, and business settings cannot be represented as recovered data.

The owner configured Neon pooled and direct connection secrets in Render and manually deployed. On 2026-12-05, `/health` and `/health/db` both returned HTTP 200; the latter reported `database=connected` and schema version `20261103230000`, matching the latest migration file. The public tenant API returned an empty list, and the expected Beratzade slug returned `tenant_not_found`. Therefore schema startup completed, while the application has no tenant or menu records yet. No data import was run because the owner explicitly requires approval first.

The reviewed menu seed contains 69 explicit product rows and expects tenant ID `89`; the repository also contains 63 static Beratzade menu images, and all 57 mapped product-image filenames exist. They are served from the Vercel static site; representative image URLs returned HTTP 200. The backend upload directory has eight files for tenant `1`, which are not used as Beratzade assets. Historical product images, user credentials, and database records were not recovered from Render.

The production menu import supports recreating the exact known tenant identity (`89`, `Beratzade Kebap & Kahvaltı Salonu`, `beratzade-kebap-kahvalti-salonu`) only when the database has no other tenant, and falls back to name matching when legacy preferred product IDs are absent. It refuses non-Neon production hosts, remains guarded by explicit production opt-in and tenant confirmation, and has a `--dry-run` mode that rolls back its transaction. A trusted CLI provisions the owner interactively without defaults or credential output; public first-user owner registration is blocked for this Beratzade tenant. Commit `1f73c67e6` is pushed to the integration branch. The follow-up changes for dry-run and owner provisioning are pending publication/deployment. Admin/POS and menu flows remain blocked until tenant/menu records are imported and an owner account is established.

References: [Render web services](https://render.com/docs/web-services), [Docker on Render](https://render.com/docs/docker), [SQLAlchemy URL configuration](https://docs.sqlalchemy.org/en/20/core/engines.html), [SQLAlchemy error reference](https://docs.sqlalchemy.org/en/20/errors.html).
