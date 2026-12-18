"""Apply the Rift deployment overlay to the verified Cinny release."""

import json
from pathlib import Path
import re
import sys
import time

dist = Path(sys.argv[1])
config = dist / "config.json"
config.write_text(json.dumps({
    "defaultHomeserver": 0,
    "homeserverList": ["rift.example"],
    "allowCustomHomeservers": False,
    "featuredCommunities": {
        "openAsDefault": False,
        "spaces": ["#rift-os:rift.example"],
        "rooms": [],
        "servers": ["rift.example"],
    },
    "hashRouter": {"enabled": True, "basename": "/"},
}, indent=2) + "\n")

index = dist / "index.html"
html = re.sub(r'(<title>|content=")Cinny(?=</title>|")', r'\1Rift Community', index.read_text())
html = re.sub(r'Yet another matrix client\.?', 'The official community for Rift OS.', html, flags=re.I)
html = re.sub(r'https://cinny\.in(?:/assets/favicon-48x48\.png)?', 'https://community.rift.example/cinny/rift-logo.png', html)
html = re.sub(r'<link\b[^>]*\brel="(?:shortcut icon|apple-touch-icon)"[^>]*>', '', html)
html = html.replace("</head>", """<link rel="icon" href="/cinny/rift-logo.png">
    <link rel="apple-touch-icon" href="/cinny/rift-logo.png">
    <link rel="manifest" href="/cinny/manifest.json">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="Rift Community">
    <meta name="mobile-web-app-capable" content="yes">
    <style>
      html, body, #root {
        height: 100dvh;
        overscroll-behavior-x: none;
        -webkit-tap-highlight-color: transparent;
      }
      @media (max-width: 1124px) {
        [class*="MembersDrawer_MembersDrawer__"] {
          width: 100% !important;
        }
      }
    </style>
    <script src="/cinny/matrix-entry.js"></script>
    </head>""")
index.write_text(html)

manifest = dist / "manifest.json"
if manifest.exists():
    settings = json.loads(manifest.read_text())
    settings.update(name="Rift Community", short_name="Rift Community",
                    description="The official community for Rift OS.",
                    start_url="/cinny/", scope="/cinny/", display="standalone",
                    theme_color="#121212", background_color="#121212",
                    icons=[
                        {"src": "/cinny/rift-logo.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                        {"src": "/cinny/rift-logo.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
                    ])
    manifest.write_text(json.dumps(settings, indent=2) + "\n")

# These colors are from Cinny's v4.12.8 dark theme and Rift's web/app.css.
palette = {
    "#1a1a1a": "#121212", "#262626": "#171717", "#333333": "#1b1b1b",
    "#404040": "#222222", "#f2f2f2": "#f2f2f2", "#bcbcbc": "#a1a1a1",
    "#b1b1b1": "#7a7a7a", "#ababab": "#6b6b6b", "#414141": "#2f2f2f",
}
for asset in (dist / "assets").glob("*.css"):
    css = asset.read_text()
    css = re.sub(r"#[0-9a-fA-F]{6}(?![\da-fA-F])",
                 lambda match: palette.get(match[0].lower(), match[0]), css)
    asset.write_text(css)

# Write build version stamp so open web/PWA/desktop clients can prompt users to reload on updates.
(dist / "version.json").write_text(
    json.dumps({"build": str(int(time.time()))}, indent=2) + "\n"
)

# Strip sourcemaps so upstream filenames and dependencies are not exposed in DevTools.
for smap in dist.rglob("*.map"):
    smap.unlink()
