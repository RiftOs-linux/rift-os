import docsData from "@/content/docs-data.json";
import type { Locale } from "./locales";

export type DocHeading = {
  id: string;
  text: string;
  level: 2 | 3;
};

export type DocSection = {
  key: string;
  title: string;
};

export type DocPage = {
  key: string;
  slug: string;
  twinSlug: string;
  section: string;
  title: string;
  description: string;
  editUrl: string;
  headings: DocHeading[];
  html: string;
  searchText: string;
};

export type DocSearchItem = {
  slug: string;
  href: string;
  title: string;
  sectionTitle: string;
  description: string;
  headings: string[];
  snippet: string;
};

const typedData = docsData as {
  sections: Record<Locale, DocSection[]>;
  pages: Record<Locale, DocPage[]>;
};

export function getDocSections(locale: Locale): DocSection[] {
  return typedData.sections[locale];
}

export function getDocs(locale: Locale): DocPage[] {
  return typedData.pages[locale];
}

export function getDocHref(locale: Locale, slug: string): string {
  const isOverview = (locale === "en" && slug === "overview") || (locale === "fr" && slug === "apercu");
  if (isOverview) {
    return locale === "en" ? "/en/docs/" : "/docs/";
  }
  return locale === "en" ? `/en/docs/${slug}/` : `/docs/${slug}/`;
}

export function getDocBySlug(locale: Locale, slug?: string): DocPage | undefined {
  const pages = getDocs(locale);
  if (!slug) {
    return pages[0];
  }
  return pages.find((p) => p.slug === slug);
}

export function getDocNeighbors(locale: Locale, slug: string): { prev?: DocPage; next?: DocPage } {
  const pages = getDocs(locale);
  const idx = pages.findIndex((p) => p.slug === slug);
  if (idx === -1) return {};
  return {
    prev: idx > 0 ? pages[idx - 1] : undefined,
    next: idx < pages.length - 1 ? pages[idx + 1] : undefined,
  };
}

export function getDocTwinHref(locale: Locale, pathname: string): string | undefined {
  const other: Locale = locale === "fr" ? "en" : "fr";
  const prefix = locale === "fr" ? "/docs/" : "/en/docs/";
  if (!pathname.startsWith(prefix)) return undefined;
  const rest = pathname.slice(prefix.length).replace(/\/+$/, "");
  if (!rest) {
    return other === "en" ? "/en/docs/" : "/docs/";
  }
  const page = getDocBySlug(locale, rest);
  if (!page) return other === "en" ? "/en/docs/" : "/docs/";
  return getDocHref(other, page.twinSlug);
}

export function getSearchIndex(locale: Locale): DocSearchItem[] {
  const sectionMap = new Map(getDocSections(locale).map((s) => [s.key, s.title]));
  return getDocs(locale).map((p) => ({
    slug: p.slug,
    href: getDocHref(locale, p.slug),
    title: p.title,
    sectionTitle: sectionMap.get(p.section) ?? p.section,
    description: p.description,
    headings: p.headings.map((h) => h.text),
    snippet: p.searchText.slice(0, 1400),
  }));
}
