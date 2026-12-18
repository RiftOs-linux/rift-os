#!/bin/sh
# Deploy rift.example. Idempotent: run it again after any change.
#
# The site lives on two servers:
#   - the pages (site/) are served as files by the web server in front
#     ($PAGES_TARGET, /var/www/rift-site);
#   - the backend (backend/: forms, help bubble, its knowledge base) runs as
#     rift-site.service on $BACKEND_TARGET, in $BACKEND_DIR.
# The web server's nginx config and the backend's systemd unit are set up on
# those servers and are not touched here: this copies the site and restarts
# the backend. Both need ssh to debian@<host> with passwordless sudo.
#
# The addresses are not in the repo: copy deploy/site.env.example to
# deploy/site.env (ignored by git) and fill it in.
#
#   deploy/deploy.sh               # tests, then deploy pages and backend
#   ONLY=pages deploy/deploy.sh    # just the pages
#   ONLY=backend deploy/deploy.sh  # just the backend
#   SKIP_TESTS=1 deploy/deploy.sh
set -eu

HERE=$(cd "$(dirname "$0")/.." && pwd)
STAGE=rift-site-stage

cd "$HERE"

if [ ! -r deploy/site.env ]; then
    echo "deploy/site.env is missing: copy deploy/site.env.example and fill it in" >&2
    exit 1
fi
. ./deploy/site.env
BACKEND_DIR=${BACKEND_DIR:-/opt/rift-site/backend}
ONLY=${ONLY:-}
case "$ONLY" in "" | pages | backend) ;; *)
    echo "ONLY must be pages or backend, not '$ONLY'" >&2
    exit 1
    ;;
esac
for name in PAGES_TARGET BACKEND_TARGET; do
    eval "value=\${$name:-}"
    if [ -z "$value" ]; then
        echo "deploy/site.env sets no $name (the site is now on two servers, see site.env.example)" >&2
        exit 1
    fi
done
# where build_support_kb.py finds the release notes and the Discord texts
export RIFT_PUBLISH RIFT_DISCORD_TEXTS

if [ "${SKIP_TESTS:-0}" != 1 ]; then
    echo "== tests"
    (cd backend && python3 -m unittest discover -s tests -t tests -q)
fi

echo "== help bubble knowledge base"
# old answers must not ship: a changed page, handbook or release note
# that is not in the file stops here
python3 -B tools/build_support_kb.py --check

EXCLUDES=$(mktemp)
trap 'rm -f "$EXCLUDES"' EXIT
# pages that are built but not public yet stay off the server
sed -n 's|^/|/site/|p' deploy/not-yet-public > "$EXCLUDES"

if [ "$ONLY" != backend ]; then
    echo "== pages -> $PAGES_TARGET"
    ssh "$PAGES_TARGET" "mkdir -p ~/$STAGE"
    rsync -rlt --safe-links --delete --delete-excluded --chmod=D755,F644 \
        --exclude-from="$EXCLUDES" site "$PAGES_TARGET:$STAGE/"
    ssh "$PAGES_TARGET" "sudo sh -s" <<REMOTE
set -eu
install -d -m 0755 -o root -g root /var/www/rift-site
rsync -rlt --safe-links --delete --chown=root:root --chmod=D755,F644 /home/debian/$STAGE/site/ /var/www/rift-site/
curl -fsS -o /dev/null -w 'pages %{http_code}\n' -H 'Host: rift.example' http://127.0.0.1/
REMOTE
fi

if [ "$ONLY" != pages ]; then
    echo "== backend -> $BACKEND_TARGET:$BACKEND_DIR"
    ssh "$BACKEND_TARGET" "mkdir -p ~/$STAGE"
    rsync -rlt --safe-links --delete --delete-excluded --chmod=D755,F644 \
        --exclude '__pycache__' --exclude '*.pyc' --exclude 'tests/' --exclude '.pytest_cache/' \
        backend README.md "$BACKEND_TARGET:$STAGE/"
    ssh "$BACKEND_TARGET" "sudo sh -s" <<REMOTE
set -eu
dir=$BACKEND_DIR
# the service must already exist there: this script does not set servers up
systemctl cat rift-site.service >/dev/null
install -d -m 0755 -o root -g root "\$dir"
rsync -rlt --safe-links --delete --exclude '__pycache__' --exclude '.pytest_cache' --chown=root:root --chmod=D755,F644 /home/debian/$STAGE/backend/ "\$dir/"
chmod 755 "\$dir/rift-site-server" "\$dir/rift-site-admin"
install -m 0644 -o root -g root /home/debian/$STAGE/README.md "\$dir/../README.md"
python3 -m compileall -q "\$dir/rift_site"
systemctl restart rift-site.service
for i in 1 2 3 4 5 6 7 8 9 10; do
    curl -fsS http://127.0.0.1:8081/api/health >/dev/null 2>&1 && break
    sleep 1
done
curl -fsS http://127.0.0.1:8081/api/health
echo
systemctl is-active rift-site.service
REMOTE
fi
echo "== done"
