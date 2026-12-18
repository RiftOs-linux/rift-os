import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { messages } from "@/content/messages";
import { getDocBySlug, getDocHref, getDocNeighbors, getDocs, getDocSections } from "@/lib/docs";
import { DocsLayout } from "@/components/docs/docs-layout";

export function generateStaticParams() {
  return getDocs("fr")
    .filter((p) => p.slug !== "apercu")
    .map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const doc = getDocBySlug("fr", slug);
  if (!doc) return { title: "Documentation — Rift OS" };
  const frUrl = `https://www.rift.example${getDocHref("fr", doc.slug)}`;
  const enUrl = `https://www.rift.example${getDocHref("en", doc.twinSlug)}`;
  return {
    title: `${doc.title} — Documentation Rift OS`,
    description: doc.description,
    alternates: { canonical: frUrl, languages: { fr: frUrl, en: enUrl } },
  };
}

export default async function FrenchDocSlugPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const doc = getDocBySlug("fr", slug);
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
