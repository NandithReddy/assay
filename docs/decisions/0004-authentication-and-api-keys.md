# 0004. Authentication: JWT sessions for people, hashed API keys for machines

- Status: accepted
- Date: 2026-12-28

## Context
Humans use the dashboard. SDKs and CI jobs ingest traces and trigger evals. Both need revocable credentials, without depending on an external identity provider for a self-hosted product.

## Decision
- Passwords are hashed with **argon2id**.
- **Short-lived JWT access tokens (15 min)** plus **opaque refresh tokens (30 days)** stored hashed. Refresh tokens rotate on every use, and reuse of an old one revokes the whole token family.
- **API keys** `ask_<prefix>_<secret>` are org-scoped and carry scopes (`ingest`, `read`, `admin`). Only a hash is stored, and the prefix allows lookup and display.
- Authorization is a central RBAC matrix (owner/admin/member/viewer), enforced by a FastAPI dependency.

## Consequences
No third-party auth dependency. SSO/OIDC can be added later as another login method that issues the same session tokens.
