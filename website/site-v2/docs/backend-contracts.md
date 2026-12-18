# Existing backend and migration boundaries

Inspected for the first site-v2 iteration. These are contracts found in the repository, not newly implemented services. The Python backend remains authoritative.

## Repository findings

`tools/build_pages.py` currently sets `V1_LIVE = True` and `DOWNLOAD_LIVE = True`. The current pages are therefore in `site/`; `site-v1/` is a previous staged snapshot. Text is paired in French and English in the Python content modules. French URLs are rooted at `/`, English at `/en/`. Earlier `/fr/` addresses are redirected by nginx.

`tools/release.json` describes Rift OS 1.0, published 2026-11-26, including the ISO URL, size and SHA-256. `tools/stats.json` contains dated counters; the homepage deliberately does not present these as live figures. `tools/site_v1_text.py` records benchmark versions and test conditions; these are not universal performance promises. `shots/README.md` describes screenshot provenance. The current published image assets are retained without alteration.

`deploy/nginx/rift-site.conf` serves static pages and forwards `/api/` to the Python service on port 8081. The streaming support endpoint has buffering disabled. Application bodies are limited to 4 KB at nginx even though the backend's application reader permits 8 KB: future forms must respect the stricter deployed limit unless infrastructure is separately changed. `deploy/deploy.sh` builds/tests and publishes the old static tree; it has not been changed to deploy Next.js. There is also a hostname discrepancy worth resolving during an eventual deployment: generated canonical URLs use `www.rift.example`, while the checked-in nginx config redirects `www` to the bare domain. This iteration retains the existing content's canonical convention.

## Public contracts

| Route | Existing behavior |
| --- | --- |
| `GET /api/health` | Service health. |
| `POST /api/subscribe` | Mailing-list signup, with double opt-in. |
| `GET/POST /api/confirm`, `GET/POST /api/unsubscribe` | Token-based mailing-list confirmation/removal; keep tokens out of logs. |
| `POST /api/join` | Application as JSON or an ordinary form; persists to SQLite before staff notification. |
| `GET /api/community` | Server-side Discord invite summary: server name/member counts, cached for ten minutes. This is not a team roster. |
| `GET /api/bugs`, `GET /api/bugs/<topic>` | Existing public bug feed. |
| `POST /api/support/chat` | JSON conversation, streamed SSE response; no buffering. |
| `POST /api/support/bug` | Bug-report submission with optional screenshot. |

### Developer applications

Source: `backend/rift_site/applications.py`, `server.py`, and `tools/site_v1.js`.

`POST /api/join` fields are `role`, `lang`, `email` or `account_token`, `discord`, `languages`, `skills`, `why`, `links`, `github`, `consent`, and the `website` honeypot. The developer role key is `developer`; other accepted keys are `beta`, `public-beta`, `beta-dev`, `moderator`, `translator`, and `other`.

The backend validates identity and consent. `why` must be 30–1500 characters; skills allow 600, languages 120; work links allow up to three HTTPS URLs and 600 characters total. The optional GitHub field normalizes a login or profile URL. The stored consent version is backend-owned (`2026-12-02` in this checkout). Translation applications require languages. Supported submitted languages are currently only `fr` and `en`; enabling Norwegian or Swedish in the frontend alone does not extend the database constraint or backend responses.

JSON replies contain `ok`, `error`, `message`, and, on a successful real submission, `reference`. Validation failures use 400; limits use 429 with `Retry-After`. Plain forms receive HTML. Validation happens before rate-limit accounting. No IP is stored with an application. The email address stays in the database/staff panel and is excluded from Discord notifications. The backend can retry webhook delivery without losing applications.

## Team roles, authentication and permissions

- `team.py` owns membership, scores, probation, grants and revocations. `staff_routes.py` exposes authenticated member/application management under `/api/staff/`.
- `grants.py` and `deploy/systemd/rift-team-grants.*` apply queued Discord roles outside the web process. Role IDs and the bot-token location are server configuration, not frontend constants.
- `staff_auth.py` currently uses a Rift-account signed-ticket flow: auth start, callback, then session creation. It verifies Ed25519 signatures, audience, expiration, state and one-use nonces. Sessions last 12 hours and store token hashes. Permission checks remain server-side.
- `/api/team/internal/*` serves machine-to-machine badge synchronization, account linking and developer events. It requires both an internal bearer token and an IP allowlist. It must never become a browser API.
- Internal linking accepts `discord` and `account_id`; staff member management also handles GitHub/email linkage. A typed username alone is not proof of account ownership.

## Next integration iteration

1. Define a privacy-filtered public roster contract backed by authoritative team membership/Discord roles. The existing staff-members response is privileged and must not be exposed to implement a public team page.
2. Implement Discord/GitHub OAuth with server-held secrets, validated state/PKCE as appropriate, secure HttpOnly sessions, and explicit authenticated account linking. The repository's staff-ticket mechanism is not an existing general-purpose Discord/GitHub OAuth implementation.
3. Adapt application forms to the existing `/api/join` contract and its field-level errors, consent, honeypot and rate limits. Keep server validation authoritative.
4. Check permissions on every protected server operation. Frontend role labels and cached Discord display data must not authorize access.
5. Separately plan Next.js hosting, same-origin API routing and a suitable CSP for Next.js assets. The existing static site's CSP and deployment script cannot be assumed to work unchanged with the new runtime.

No OAuth endpoints, account-linking writes, bot calls, fake team roster or replacement database have been added in this iteration.
