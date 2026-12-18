# Rift OS · site-v2

The first App Router iteration of the Rift OS website: French and English homepages, the Rift Night design system, responsive navigation, screenshot gallery and footer. The original secondary pages remain available at their existing addresses.

## Run and validate

```sh
npm ci
npm run dev
```

French: `http://localhost:3000/`. English: `http://localhost:3000/en/`.

```sh
npm run build
npm run typecheck
npm run lint
npm run start -- --hostname 127.0.0.1 --port 3000
# In another terminal, with the production server running:
npm run check:site
```

`check:site` checks both rendered homepages, their internal links and assets, all 68 preserved pages against the original article HTML and checks their shared navigation/footer, historical redirects, query preservation and 404 behavior. Set `SITE_URL` to use a different local port. It does not submit forms or call the Python API.

Turbopack needs permission to bind a local worker port even during a production build. A restricted sandbox can block that operation. Browser visual and interaction QA still needs a browser; HTTP checks do not replace it.

## Structure

- `src/app/(fr)` and `src/app/(en)/en`: static pages and language-specific root layouts. Separate roots set the correct HTML language without cookies, request-time rendering or a language-detection redirect.
- `src/components`: server-rendered homepage, shell, header, footer and shared UI. `mobile-nav`, `desktop-gallery` and the route-aware language link are Client Components.
- `src/content/messages.ts`: French and English dictionaries checked against the same TypeScript interface.
- `src/lib/locales.ts`: locale registry, established page paths and external project links. Norwegian Bokmål (`nb`) and Swedish (`sv`) are recorded as planned, not exposed as untranslated pages. To enable either, add its dictionary, localized routes, layout, metadata alternates and screenshot translations.
- `src/lib/metadata.ts`: canonical URLs, language alternates and social metadata.
- `src/lib/legacy.ts` and the two `[...slug]` pages: render the unchanged legacy article/form HTML inside the shared shell. Original content CSS is scoped away from the navigation and footer; original scripts still run.
- `src/app/globals.css`: Tailwind import, design tokens, component styles and responsive layouts.
- `public/assets`: unmodified official SVGs and existing screenshots, plus assets required by the preserved pages. Images and fonts require no external service. The typography uses the existing local Inter/system-font approach.
- `public/legacy` and `src/content/legacy-routes.json`: a migration snapshot and explicit route map.

## Visual direction

Graphite `#141318`, near-black `#100F13`, pale text `#F1F0F4`, violet `#7B3CFF` and accessible violet text `#B48CFF` come from the existing Rift Night palette. Large product screenshots, a direct product introduction, thin section rules and a pale editorial section establish the hierarchy. No stock illustrations, gradients, invented benchmarks or new tracking.

Native links and a native mobile disclosure remain usable without JavaScript. The screenshot tabs support arrow keys, Home and End, roving focus and ARIA tab relationships. Focus styles, a skip link, descriptive image alternatives and reduced-motion behavior are included.

## Preserving the existing website

The current published source is `../site`; `../site-v1` is an older staged version. The importer copies the current site's secondary HTML and assets without changing the originals:

```sh
npm run import:legacy
```

This is an explicit refresh, not a build prerequisite. `site-v2` builds independently from its own snapshot. Existing pages keep their original article content, forms, scripts and `/api/...` contracts. App Router adapters add the same navigation and footer as the homepage at each original address. The language switch links to the equivalent article. Scoped legacy styles retain the article and form layouts without restyling the shared shell. New page components can replace each adapter individually. French `/fr/...`, `/download`, `/roadmap` and explicit `index.html` aliases redirect permanently. Direct `/legacy/...` requests receive `X-Robots-Tag: noindex`; public canonical routes remain indexable. The existing sitemap, robots file and verification token are retained.

This iteration does not connect a new API client or add OAuth. The production nginx configuration currently sends `/api/` to the Python service; the Next.js preview alone does not serve that service. Preserved forms and dynamic community/support features need that existing same-origin API routing to function. No backend or deployment files have been changed. See [the backend and migration notes](docs/backend-contracts.md) before implementing integrations.

## Source of content

Release 1.0 and its date: `../tools/release.json`; launch flags: `../tools/build_pages.py`. Product claims, localized route names and limitations: `../tools/site_v1_text.py`, `site_v1_more_text.py` and `site_v1_join_text.py`. Brand tokens: `../site/assets/site.css`. Screenshots: `../site/assets/shots` (1600 × 1000 originals). Existing legal content is preserved verbatim, including its existing status.

Nothing in this project publishes, commits, pushes or changes the deployment infrastructure.

## Team directory

The bilingual Team page is at `/equipe/` and `/en/team/`, under Community in the shared navigation. It shows a coming-soon state until `TEAM_API_URL` is configured. The typed server-only provider validates real responses; no member data is bundled. See [the proposed API contract](docs/team-api.md) for configuration, schema, state handling and future bot responsibilities. No authentication or Python backend changes are included.
