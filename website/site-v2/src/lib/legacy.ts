import "server-only";
import { readFileSync } from "node:fs";
import path from "node:path";
import { cache } from "react";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import legacyRoutes from "@/content/legacy-routes.json";
import type { Locale } from "./locales";
import { siteOrigin } from "./metadata";

export const getLegacyPage = cache((pathname: string) => {
  const route = legacyRoutes.find((entry) => entry.source === pathname);
  if (!route) notFound();
  const html = readFileSync(path.join(process.cwd(), "public", route.destination), "utf8");
  const main = html.match(/<main\b[^>]*>([\s\S]*?)<\/main>/);
  if (!main) throw new Error(`Missing content in ${pathname}`);
  return {
    content: main[1],
    classes: html.match(/<body class="([^"]*)"/)?.[1] ?? "v1",
    mainClass: html.match(/<main\b[^>]*class="([^"]*)"/)?.[1],
    title: decode(html.match(/<title>(.*?)<\/title>/)?.[1] ?? "Rift OS"),
    description: decode(html.match(/<meta name="description" content="([^"]*)"/)?.[1] ?? ""),
    alternates: Object.fromEntries([...html.matchAll(/<link rel="alternate" hreflang="([^"]*)" href="([^"]*)"/g)].map((match) => [match[1], match[2]])),
    scripts: [...html.matchAll(/<script src="([^"]*)"/g)]
      .map((match) => match[1])
      .filter((src) => !src.startsWith("/assets/support.js") && !src.startsWith("/assets/lang.js")),
    structuredData: html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)?.[1],
  };
});

function decode(value: string) {
  return value.replace(/&#(x[\da-f]+|\d+);|&(amp|quot|apos|lt|gt);/gi, (_, code: string, entity: string) =>
    code ? String.fromCodePoint(code[0].toLowerCase() === "x" ? parseInt(code.slice(1), 16) : Number(code))
      : ({ amp: "&", quot: '"', apos: "'", lt: "<", gt: ">" }[entity.toLowerCase()] ?? ""));
}

export function legacyParams(locale: Locale) {
  return legacyRoutes.filter((entry) => entry.source.startsWith("/en/") === (locale === "en"))
    .map((entry) => ({ slug: entry.source.slice(locale === "en" ? 4 : 1, -1).split("/") }));
}

export function legacyMetadata(pathname: string, locale: Locale): Metadata {
  const page = getLegacyPage(pathname);
  return {
    metadataBase: new URL(siteOrigin),
    title: page.title,
    description: page.description,
    icons: { icon: "/assets/favicon.svg" },
    alternates: { canonical: pathname, languages: page.alternates },
    openGraph: {
      type: "website", siteName: "Rift OS", title: page.title,
      description: page.description, url: pathname,
      locale: locale === "en" ? "en_GB" : "fr_FR",
      images: [`/assets/shots/desktop-${locale}-1600.jpg`],
    },
    twitter: { card: "summary_large_image" },
  };
}

export const legacyStyles = cache(() => {
  const css = ["site.css", "v1.css"].map((name) =>
    readFileSync(path.join(process.cwd(), "public/assets", name), "utf8")
      .replace(/(^|\n)\s*(?:html|body)\s*\{[^}]*\}/g, "")
      .replace(/:root/g, ":scope")
  ).join("\n");
  return `@scope (body) to (.site-header, .site-footer, .skip-link) {\n${css}\n.legacy-content { background: none; }\n}`;
});
