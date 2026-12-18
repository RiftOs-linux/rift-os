import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { messages } from "@/content/messages";
import { getDocBySlug, getDocHref, getDocNeighbors, getDocs, getDocSections } from "@/lib/docs";
import { DocsLayout } from "@/components/docs/docs-layout";

export function generateMetadata(): Metadata {
  const doc = getDocBySlug("fr");
  return {
    title: doc ? `${doc.title} — Rift OS` : "Documentation — Rift OS",
    description: doc?.description ?? "Documentation complète de Rift OS 1.0.",
    alternates: {
      canonical: "https://www.rift.example/docs/",
      languages: { fr: "https://www.rift.example/docs/", en: "https://www.rift.example/en/docs/" },
    },
  };
}

export default function FrenchDocsHomePage() {
  const doc = getDocBySlug("fr");
  if (!doc) notFound();
  const sections = getDocSections("fr");
  const sidebarDocs = getDocs("fr").map((p) => ({
    slug: p.slug,
    href: getDocHref("fr", p.slug),
    section: p.section,
    title: p.title,
  }));
  const { prev, next } = getDocNeighbors("fr", doc.slug);
  return (
    <DocsLayout
      locale="fr"
      sections={sections}
      sidebarDocs={sidebarDocs}
      current={doc}
      prev={prev ? { title: prev.title, href: getDocHref("fr", prev.slug) } : undefined}
      next={next ? { title: next.title, href: getDocHref("fr", next.slug) } : undefined}
      ui={messages.fr.docsUi}
    />
  );
}
