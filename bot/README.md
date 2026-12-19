# Rift OS Bot

The bot of the Rift OS Discord server, and the tools that publish Rift's
code and updates. This page is the map: what each part does and where its
code is. New here? Read the
[contributor guide](https://github.com/RiftOs-linux/.github/blob/main/CONTRIBUTING.md) first.

## The bot

| Part | What it does | Code |
|---|---|---|
| Support assistant | Answers questions in the help forum, from the same knowledge base as the help bubble on rift.example | [`website/backend/rift_site/discord_gateway.py`](https://github.com/RiftOs-linux/rift-os/blob/main/website/backend/rift_site/discord_gateway.py), [`discord_ai.py`](https://github.com/RiftOs-linux/rift-os/blob/main/website/backend/rift_site/discord_ai.py) |
| Knowledge base | The facts both assistants answer from | [`support_facts.md`](https://github.com/RiftOs-linux/rift-os/blob/main/website/backend/rift_site/support_facts.md), built into `support_kb.json` by `website/tools/build_support_kb.py` |
| Team roles | Gives and removes the Discord roles of Rift Team members when staff accept or revoke them (every 3 minutes) | [`website/backend/rift_site/grants.py`](https://github.com/RiftOs-linux/rift-os/blob/main/website/backend/rift_site/grants.py) |
| Account badges | Puts the `developer` and `beta-tester` badges on Rift accounts, which open the Dev and Beta channels | [`website/deploy/data-01/rift-team-badges`](https://github.com/RiftOs-linux/rift-os/blob/main/website/deploy/data-01/rift-team-badges) |
| Server tag counter | Keeps the "RIFT tag" stats channel up to date | [`discord/tagstat.js`](discord/tagstat.js) (here) |

The Python parts live under `website/` in this repository on purpose: they
share its knowledge base, its team database and its tests, and they are
deployed with it. Copying them here would give two versions that drift apart.
Open pull requests for them in `rift-os`.

### Run it yourself

- Support assistant: `pip install discord.py aiohttp`, set the variables of
  [`website/deploy/discord-ai.env.example`](https://github.com/RiftOs-linux/rift-os/blob/main/website/deploy/discord-ai.env.example)
  to your own test server, put your test bot token in a file named
  `discord-bot-token` in a private folder, then
  `cd backend && CREDENTIALS_DIRECTORY=<that folder> python3 -m rift_site.discord_gateway`.
  Tests: `cd backend && python3 -m unittest discover -s tests -t tests`.
- Tag counter: copy [`.env.example`](.env.example), then
  `node --env-file=.env discord/tagstat.js` (Node 20 or later).

Use your own test server and bot. Never paste a token in an issue, a pull
request or a commit.

## Publishing

### Packages: Rift Update channels

Every package goes through four channels, one APT suite each:

    build -> Dev -> Beta -> Public Beta -> Stable
             resolute-dev  resolute-beta  resolute-public-beta  resolute

| Channel | Who gets it | What reaches it |
|---|---|---|
| Dev | accounts with the `developer` badge | every build, as soon as it is built |
| Beta | accounts with the `beta-tester` badge | the build with the fixes for what Dev found |
| Public Beta | anyone who signs up on rift.example | the public beta |
| Stable | everyone | finished versions |

The tools are under `iso/` in this repository: `tools/publish-repo` writes one
channel (`--suite resolute-dev --debs DIR`) or promotes the one below it
(`--suite resolute-beta --from-suite resolute-dev`), and
`tools/publish-mirrors` copies the signed tree to dl.rift.example and
GitHub Pages. Full guide:
[`iso/tools/publishing.md`](https://github.com/RiftOs-linux/rift-os/blob/main/iso/tools/publishing.md).
Only maintainers publish; a contributor's part ends with a merged pull request.

### Source code: the mirrors

GitHub is the reference copy. [`publishing/`](publishing/) copies every
repository to Codeberg, GitLab, git.rift.example and dl.rift.example/git:

- `mirror-sync.py` pushes the branches GitHub publishes (`main`, `dev`,
  `hotfix/*` and tags) to Codeberg, GitLab and Forgejo. `--check` only
  reports what is behind.
- `publish-git-mirror.py` rebuilds the plain-HTTPS copies on
  dl.rift.example/git from the same refs.
- `mirror-all` runs both, hourly through `systemd/rift-mirror-sync.timer`.

Keys come from files named in the environment (see [`.env.example`](.env.example)),
never from the command line.

## License

GPL-3.0-or-later (`LICENSE`).
