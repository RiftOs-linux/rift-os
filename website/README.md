# rift.example

The website of Rift OS, French first, English too: static pages, a
small Python backend for the mailing list (double opt-in), bug reports and
the help bubble, and the files to deploy it.

- `site/` the pages, built by `tools/build_pages.py` (committed)
- `backend/` the server (Python, standard library only)
- `deploy/` nginx, systemd and firewall files, and `deploy.sh`
- `tools/` page and text builders

## The V1 site (not online yet)

`site-v1/` is written by the same build (`tools/site_v1.py`, text in
`tools/site_v1_text.py`, `tools/site_v1_join_text.py` and
`tools/legal_v1_text.py`). It adds the "Join the team" pages, the Community
page and the V1 legal pages (marked as a draft). Two backend endpoints serve it:

- `POST /api/join`: an application (JSON or a plain form). Kept in the
  backend's SQLite file (`applications` table, no IP address), then posted
  to a private staff channel through a Discord webhook. The webhook address
  is read from `/etc/rift-site/join-webhook` (one line, a
  `https://discord.com/api/webhooks/<id>/<token>` address, root only, 0600);
  systemd hands it over as the credential `smtp_join-webhook`. Without it,
  applications are still kept and sent once it exists
  (`rift-site-admin applications notify`).
- `GET /api/community`: the Discord server name, member and online counts,
  asked from Discord's public invite address by the server, kept 10 minutes.

`rift-site-admin applications count|list|show|notify|delete|forget` reads
and manages the applications until the staff panel exists.

## Build the pages

    python3 tools/build_pages.py

## Test

    cd backend && python3 -m unittest discover -s tests -t tests

## Deploy

Copy `deploy/site.env.example` to `deploy/site.env` (not in git), fill in
the addresses, then run `deploy/deploy.sh`. It runs the tests first.

## License

GPL-3.0-or-later (`LICENSE`).

## Links

- Website: https://www.rift.example
- Discord: https://discord.gg/rift (questions, bug reports, news)


## Rift OS Discord bot

The support gateway lives in `backend/rift_site/discord_gateway.py`. The
Discord role and avatar worker lives in `backend/rift_site/grants.py`, and the
site serves its public roster at `/api/team/public`.

The gateway uses Python with `discord.py` and `aiohttp`. Configure it with
`deploy/discord-ai.env.example` and the systemd unit in `deploy/systemd/`.
The Discord bot token and optional Claude API key are loaded at runtime as
systemd credentials. When Claude is unavailable, the bot uses the configured
Ollama endpoint. The sample Ollama address is loopback.

## Source publishing

`tools/publish_source.py` publishes the reviewed website `main` from a fixed,
root-owned checkout on the Rift release host. It verifies GitHub, GitLab,
Codeberg, Forgejo, and the Cloudflare Git mirror individually. The command
takes no arguments. It uses host-managed credentials and publishes by
fast-forward only.

On the release host, authorized operators run
`sudo /usr/local/sbin/rift-publish-source`. A host administrator can delegate
that exact command to approved maintainers through the `rift-publishers`
system group. Publishing access is assigned explicitly. A Trust Score, lab
access, or Discord role alone grants no publishing access.
