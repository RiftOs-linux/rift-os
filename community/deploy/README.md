# Putting Rift Community (Matrix) online

Complete production deployment and Discord cutover guide for Rift Community on Matrix.

## Architecture

- **Homeserver (`prod-01`):** `tuwunel.service` on `192.168.8.201:8008` (`server_name = "rift.example"`, federation disabled, EdDSA JWT login enabled, local presence enabled, 32 MiB media limit). See `deploy/tuwunel.toml.example`.
- **Auth & SSO bridge (`prod-01`):** `rift-community.service` on `192.168.8.201:8790` — exchanges Rift Account tickets (`rc1.*`, including desktop D-Bus silent login and browser `prompt=none` silent SSO), issues short-lived Matrix JWTs (`POST /api/matrix/token`), passes short-lived Rift Account avatar tokens (`av1.*`) for automatic Matrix avatar sync, and exposes `GET /api/stats`.
- **Account server (`data-01`):** `rift-account-server` — issues `POST /v1/community/ticket` (desktop auto-connect), `GET /account/community/ticket?prompt=none` (browser silent SSO), and `GET /v1/community/avatar` (CORS-scoped Rift Account profile picture handoff).
- **Web client (`infra-01`):** Branded Cinny v4.12.8 built with `deploy/build-cinny.sh` and served at `/srv/rift-matrix/cinny/` via `deploy/nginx-matrix.conf` (E2EE via `matrix-sdk-crypto-wasm`, image uploads, encrypted DMs, Discord-style status/presence picker, Rift Night theme, clean sign-out handoff).
- **Bots (`prod-01`):**
  - `rift-matrix-assistant.service` (`@rift-assistant:rift.example`): AI support assistant in `#help`, threads, `@mentions`, replies, and DMs (Claude primary + Ollama fallback, `support_facts.md` + `support_kb.json`).
  - `rift-matrix-staff.service` (`@rift-staff:rift.example`): private support tickets (`!ticket`, `!claim`, `!priority`, `!close` with Markdown transcripts in `#ticket-logs`, `!reopen`, `!tickets`), full moderation (`!warn`, `!mute`, `!kick`, `!ban`, `!purge`, `!lock`/`!unlock`, `!announce`, `!whois`, `!sync-roles`), timed auto-unmute/unban, and `#server-logs` / `#bot-actions` audit logging.
  - `rift-matrix-sync.timer`: reconciles Rift Account roles, badges, mutes, bans, and private beta/team room memberships every 5 minutes.

## Deployment steps

1. **Account server (`data-01`):** Build and deploy `rift-account-server` with `/v1/community/ticket`, `prompt=none`, and `/v1/community/avatar`.
2. **Community bridge (`prod-01`):**
   - `cargo build --release --locked` and install to `/opt/rift/community/rift-community`.
   - Copy `tools/` and `bots/` to `/opt/rift/community/`.
   - Ensure `/etc/rift-community/server.env` has `RIFT_COMMUNITY_MATRIX_SEED` (matching Tuwunel's EdDSA public key).
   - Restart `rift-community.service` (runs migrations `0003_matrix.sql` and `0004_avatar.sql` automatically).
3. **Tuwunel (`prod-01`):**
   - Update `/etc/tuwunel/tuwunel.toml` from `deploy/tuwunel.toml.example` (ensure `max_request_size = "32 MiB"`, `[global.presence]` `allow_local = true`, and `well_known.client = "https://community.rift.example"`).
   - Reload/restart `tuwunel.service`.
4. **Provision spaces, rooms, bots, and seed messages (`prod-01`):**
   - Log in the provisioning admin, `@rift-staff:rift.example`, and `@rift-assistant:rift.example` via JWT.
   - Run:
     ```sh
     RIFT_MATRIX_ADMIN_TOKEN=... python3 /opt/rift/community/tools/matrix-rooms.py provision \
       --homeserver http://127.0.0.1:8008 --domain rift.example \
       --staff-bot @rift-staff:rift.example --assistant-bot @rift-assistant:rift.example
     RIFT_MATRIX_ADMIN_TOKEN=... python3 /opt/rift/community/tools/matrix-rooms.py seed \
       --homeserver http://127.0.0.1:8008 --domain rift.example \
       --roadmap-json /opt/rift/site/tools/roadmap.json
     ```
5. **Cinny & Nginx (`infra-01`):**
   - Build Cinny on `claude` (`sh deploy/build-cinny.sh /tmp/cinny-dist`) and deploy `/tmp/cinny-dist` to `/srv/rift-matrix/cinny/` on `infra-01`.
   - Include `deploy/nginx-matrix.conf` in `/etc/nginx/sites-enabled/rift-community` and `deploy/nginx-matrix-discovery.conf` in `/etc/nginx/sites-enabled/rift`.
   - `nginx -t && systemctl reload nginx`.
6. **Bots & Sync timer (`prod-01`):**
   - Install `deploy/rift-matrix-assistant.service`, `deploy/rift-matrix-staff.service`, `deploy/rift-matrix-sync.service`, and `deploy/rift-matrix-sync.timer` to `/etc/systemd/system/`.
   - Enable and start them (`systemctl enable --now rift-matrix-assistant rift-matrix-staff rift-matrix-sync.timer`).
7. **Desktop package (`rift-community`):**
   - Build and publish `rift-community` package with `rift-community-window` + updated `app/rift-community.qml` (tray, notifications, Qt6 load handling, and `org.rift.account` silent auto-connect).
8. **Replace Discord:**
   - Merge the `website` cutover branch (`feat/replace-discord-with-matrix`) so `rift.example` points Community links, live member counters, and AI support referrals to `https://community.rift.example`.
   - Post the migration announcement in Discord `#announcements`, lock Discord channels read-only, and disable `rift-discord-ai.service` once everyone has moved.
