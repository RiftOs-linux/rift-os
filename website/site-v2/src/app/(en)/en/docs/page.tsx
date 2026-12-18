import type { Metadata } from "next";
import { messages } from "@/content/messages";
import { getDocBySlug, getDocHref, getDocNeighbors, getDocs, getDocSections } from "@/lib/docs";
import { DocsLayout } from "@/components/docs/docs-layout";
import { notFound } from "next/navigation";

export function generateMetadata(): Metadata {
  const doc = getDocBySlug("en");
  return {
    title: doc ? `${doc.title} — Rift OS` : "Documentation — Rift OS",
    description: doc?.description ?? "Complete documentation for Rift OS 1.0.",
    alternates: {
      canonical: "https://www.rift.example/en/docs/",
      languages: { en: "https://www.rift.example/en/docs/", fr: "https://www.rift.example/docs/" },
    },
  };
}

export default function EnglishDocsHomePage() {
  const doc = getDocBySlug("en");
  if (!doc) notFound();
  const sections = getDocSections("en");
  const sidebarDocs = getDocs("en").map((p) => ({
    slug: p.slug,
    href: getDocHref("en", p.slug),
    section: p.section,
    title: p.title,
  }));
  const { prev, next } = getDocNeighbors("en", doc.slug);
  return (
    <DocsLayout
      locale="en"
      sections={sections}
      sidebarDocs={sidebarDocs}
      current={doc}
      prev={prev ? { title: prev.title, href: getDocHref("en", prev.slug) } : undefined}
      next={next ? { title: next.title, href: getDocHref("en", next.slug) } : undefined}
      ui={messages.en.docsUi}
    />
  );
}
