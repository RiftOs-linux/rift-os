"""The Trust Score board's buttons (◀ ▶ Search), answered by the Rift Assistant
gateway from board.json, which the grants worker writes. Pure functions: the
gateway turns these dicts into an embed and buttons, always ephemeral."""

import json

BOARD_FILE = "/var/lib/rift-team-board/board.json"
SEARCH_MODAL = "trustboard:searchmodal"
COLOR = 0x7C4DFF


def load(path=BOARD_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            board = json.load(f)
    except (OSError, ValueError):
        return None
    return board if isinstance(board, dict) and isinstance(board.get("rows"), list) else None


def _line(rank, r):
    week = r.get("week") or 0
    return "`%2d.` **%s**  %d%s, level %d%s" % (
        rank, r["name"], r["score"], " (%+d in 7 days)" % week if isinstance(week, int) and week else "",
        r["level"], " (frozen)" if r.get("frozen") else "")


def page_of(custom_id):
    if not custom_id.startswith("trustboard:p:"):
        return None
    try:
        return int(custom_id.rsplit(":", 1)[1])
    except ValueError:
        return 0


def page(board, n):
    size = board.get("per_page") if isinstance(board.get("per_page"), int) and board["per_page"] > 0 else 15
    rows = board["rows"]
    pages = max(1, -(-len(rows) // size))
    n = min(max(0, n), pages - 1)
    lines = [_line(n * size + i + 1, r) for i, r in enumerate(rows[n * size:(n + 1) * size])]
    return {"title": "Rift Team Trust Score", "description": "\n".join(lines) or "Nobody yet.",
            "footer": "Page %d/%d · only you see this" % (n + 1, pages),
            "buttons": [
                {"custom_id": "trustboard:p:%d" % (n - 1), "emoji": "◀", "disabled": n == 0},
                {"custom_id": "trustboard:p:%d" % (n + 1), "emoji": "▶", "disabled": n >= pages - 1},
                {"custom_id": "trustboard:search", "emoji": "\U0001f50d", "label": "Search", "disabled": False}]}


def search(board, query):
    q = str(query or "").strip().lower()
    found = [(i + 1, r) for i, r in enumerate(board["rows"]) if q and q in r["name"].lower()]
    return {"title": 'Trust Score: "%s"' % q[:40],
            "description": "\n".join(_line(rank, r) for rank, r in found[:25]) or "Nobody matches.",
            "footer": "%d found · only you see this" % len(found), "buttons": []}
