# 0002. Multi-tenancy with shared schema and Postgres row-level security

- Status: accepted
- Date: 2026-12-28

## Context
Many organizations share one deployment. A missed `WHERE org_id = ...` in application code is the classic cross-tenant data leak.

## Decision
Shared tables with an `org_id` column on every tenant-scoped row, **plus Postgres row-level security** as a second, database-enforced layer. The API connects as a non-superuser role, and each request runs `SET LOCAL app.org_id = ...` inside its transaction. Policies compare `org_id` to that setting.

Alternatives rejected: schema-per-tenant (migration fan-out, connection churn) and database-per-tenant (operational cost, unnecessary at this scale).

## Consequences
A bug in application filtering cannot leak another tenant's data. Background jobs must set the tenant explicitly. Cross-tenant tests are mandatory for every new tenant table.
