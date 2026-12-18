import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { messages } from "@/content/messages";
import { getDocBySlug, getDocHref, getDocNeighbors, getDocs, getDocSections } from "@/lib/docs";
import { DocsLayout } from "@/components/docs/docs-layout";

export function generateStaticParams() {
  return getDocs("en")
    .filter((p) => p.slug !== "overview")
    .map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const doc = getDocBySlug("en", slug);
  if (!doc) return { title: "Documentation — Rift OS" };
  const enUrl = `https://www.rift.example${getDocHref("en", doc.slug)}`;
  const frUrl = `https://www.rift.example${getDocHref("fr", doc.twinSlug)}`;
  return {
    title: `${doc.title} — Rift OS Docs`,
    description: doc.description,
    alternates: { canonical: enUrl, languages: { en: enUrl, fr: frUrl } },
  };
}

export default async function EnglishDocSlugPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const doc = getDocBySlug("en", slug);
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
