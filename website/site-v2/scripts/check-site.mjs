import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const origin = process.env.SITE_URL || "http://127.0.0.1:3000";
const routes = JSON.parse(await readFile(new URL("../src/content/legacy-routes.json", import.meta.url), "utf8"));
const targets = new Set(["/robots.txt", "/sitemap.xml", "/assets/favicon.svg"]);

for (const [path, lang, heading] of [["/", "fr", "Rift OS, pour retrouver vos habitudes sur Linux."], ["/en/", "en", "Rift OS brings your Windows habits to Linux."]]) {
  const response = await fetch(new URL(path, origin));
  assert.equal(response.status, 200, path);
  const html = await response.text();
  assert.match(html, new RegExp(`<html[^>]*lang="${lang}"`));
  assert.equal((html.match(/<h1[ >]/g) || []).length, 1, "One primary heading");
  assert.ok(html.includes(heading));
  assert.ok(html.includes(`https://www.rift.example${path}`));
  assert.ok(html.includes('hrefLang="fr"') && html.includes('hrefLang="en"'));
  assert.ok(html.includes(`desktop-${lang}-1600.webp`), `Single real desktop screenshot: ${path}`);
  assert.ok(html.includes('id="fit"'), `Honest "Is Rift for you?" section: ${path}`);
  assert.ok(html.includes(`id="${lang === "fr" ? "avis" : "reviews"}"`), `Reviews section on the home page: ${path}`);
  assert.ok(html.includes('href="#main"'));
  assert.ok(html.includes('href="https://discord.gg/rift"'), `Discord link: ${path}`);
  assert.ok(html.includes('class="discord-card"'), `Discord card on the home page: ${path}`);
  assert.equal(response.headers.get("x-content-type-options"), "nosniff");
  assert.notEqual(response.headers.get("x-robots-tag"), "noindex");
  for (const match of html.matchAll(/(?:href|src)="(\/[^"#]*)"/g)) {
    targets.add(match[1].replaceAll("&amp;", "&"));
  }
  console.log(`PASS ${path}: language, metadata, navigation, single screenshot, fit and reviews sections and main heading`);
}

for (const docPath of ["/docs/", "/en/docs/", "/docs/installer/", "/en/docs/installing/", "/en/docs/gaming/", "/docs/jeux/", "/en/docs/for-developers/"]) {
  const response = await fetch(new URL(docPath, origin));
  assert.equal(response.status, 200, docPath);
  const html = await response.text();
  assert.ok(html.includes('class="docs-sidebar"'), `Docs sidebar: ${docPath}`);
  assert.ok(html.includes('class="docs-toc"'), `Docs On this page ToC: ${docPath}`);
  assert.ok(html.includes('class="docs-edit-link"'), `Docs Edit on GitHub link: ${docPath}`);
  assert.ok(html.includes('class="docs-pager"'), `Docs Prev/Next pagination: ${docPath}`);
}
console.log("PASS bilingual documentation hub: sidebar, ToC, edit link, prev/next pager");

for (const route of routes) {
  const response = await fetch(new URL(route.source, origin));
  assert.equal(response.status, 200, route.source);
  assert.notEqual(response.headers.get("x-robots-tag"), "noindex", route.source);
  const expected = await readFile(new URL(`../public${route.destination}`, import.meta.url), "utf8");
  const html = await response.text();
  const content = expected.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)?.[1];
  assert.ok(content && html.includes(content), `Unchanged article and forms: ${route.source}`);
  assert.equal((html.match(/class="site-header"/g) || []).length, 1, route.source);
  assert.equal((html.match(/class="site-footer"/g) || []).length, 1, route.source);
  assert.ok(!html.includes('class="topbar"'), `Replaced old navigation: ${route.source}`);
}
console.log(`PASS ${routes.length} preserved pages: HTTP 200, original content and shared navigation/footer`);

for (const target of targets) {
  // /api/ is the backend (sign-in, reviews), behind nginx in production, not this server
  if (target.startsWith("/api/")) continue;
  const response = await fetch(new URL(target, origin));
  assert.equal(response.status, 200, target);
  await response.arrayBuffer();
}
console.log(`PASS ${targets.size} homepage links and assets`);

for (const [from, to] of [["/fr/", "/"], ["/fr/installer/?from=test", "/installer/?from=test"], ["/download/", "/en/download/"], ["/roadmap/", "/en/whats-new/"], ["/en/index.html", "/en/"], ["/bureau/index.html", "/bureau/"], ["/avis/", "/#avis"], ["/avis/index.html", "/#avis"], ["/en/reviews/", "/en/#reviews"], ["/en/reviews/?a=1", "/en/?a=1#reviews"]]) {
  const response = await fetch(new URL(from, origin), { redirect: "manual" });
  assert.equal(response.status, 308, from);
  assert.equal(new URL(response.headers.get("location"), origin).href, new URL(to, origin).href, from);
}
assert.equal((await fetch(new URL("/this-page-does-not-exist/", origin))).status, 404);
assert.equal((await fetch(new URL(routes[0].destination, origin))).headers.get("x-robots-tag"), "noindex");
console.log("PASS historical redirects (old reviews pages too), query preservation, 404 and snapshot indexing protection");
