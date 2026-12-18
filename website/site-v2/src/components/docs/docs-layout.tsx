"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, ArrowRight, ExternalLink, Menu, MessageSquare, Search, X } from "lucide-react";
import type { DocPage, DocSection } from "@/lib/docs";
import { externalLinks, type Locale } from "@/lib/locales";

type SidebarDoc = {
  slug: string;
  href: string;
  section: string;
  title: string;
};

type DocsLayoutProps = {
  locale: Locale;
  sections: DocSection[];
  sidebarDocs: SidebarDoc[];
  current: DocPage;
  prev?: { title: string; href: string };
  next?: { title: string; href: string };
  ui: {
    title: string;
    sidebarLabel: string;
    filterPlaceholder: string;
    onThisPage: string;
    previous: string;
    next: string;
    editPage: string;
    menuButton: string;
    closeMenu: string;
    needHelp: string;
    communityLink: string;
  };
};

export function DocsLayout({
  sections,
  sidebarDocs,
  current,
  prev,
  next,
  ui,
}: DocsLayoutProps) {
  const [filter, setFilter] = useState("");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [activeId, setActiveId] = useState<string>(current.headings[0]?.id ?? "");

  const currentSection = sections.find((s) => s.key === current.section);

  const grouped = useMemo(() => {
    const q = filter.trim().toLowerCase();
    return sections
      .map((sec) => ({
        section: sec,
        pages: sidebarDocs.filter(
          (p) =>
            p.section === sec.key &&
            (!q || p.title.toLowerCase().includes(q) || sec.title.toLowerCase().includes(q))
        ),
      }))
      .filter((g) => g.pages.length > 0);
  }, [sections, sidebarDocs, filter]);

  useEffect(() => {
    const ids = current.headings.map((h) => h.id);
    if (!ids.length) return;
    const elements = ids
      .map((id) => document.getElementById(id))
      .filter((el): el is HTMLElement => el !== null);
    if (!elements.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActiveId(entry.target.id);
            break;
          }
        }
      },
      { rootMargin: "-90px 0px -70% 0px", threshold: 0.1 }
    );
    for (const el of elements) observer.observe(el);
    return () => observer.disconnect();
  }, [current.headings]);

  const sidebarContent = (
    <div className="docs-sidebar-inner">
      <div className="docs-filter-wrap">
        <Search size={14} aria-hidden="true" className="docs-filter-icon" />
        <input
          type="search"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder={ui.filterPlaceholder}
          className="docs-filter-input"
          aria-label={ui.filterPlaceholder}
        />
      </div>
      <nav aria-label={ui.sidebarLabel} className="docs-nav-groups">
        {grouped.map(({ section, pages }) => (
          <div key={section.key} className="docs-nav-group">
            <div className="docs-nav-heading">{section.title}</div>
            <ul>
              {pages.map((page) => {
                const isActive = page.slug === current.slug;
                return (
                  <li key={page.slug}>
                    <a
                      href={page.href}
                      className={isActive ? "docs-nav-link is-active" : "docs-nav-link"}
                      aria-current={isActive ? "page" : undefined}
                      onClick={() => setDrawerOpen(false)}
                    >
                      {page.title}
                    </a>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
    </div>
  );

  return (
    <div className="docs-shell container">
      <div className="docs-mobile-bar">
        <button
          type="button"
          className="docs-mobile-toggle"
          onClick={() => setDrawerOpen((v) => !v)}
          aria-expanded={drawerOpen}
        >
          {drawerOpen ? <X size={16} aria-hidden="true" /> : <Menu size={16} aria-hidden="true" />}
          <span>{drawerOpen ? ui.closeMenu : ui.menuButton}</span>
        </button>
        {currentSection && <span className="docs-mobile-crumb">{currentSection.title}</span>}
      </div>

      {drawerOpen && <aside className="docs-mobile-drawer">{sidebarContent}</aside>}

      <div className="docs-grid">
        <aside className="docs-sidebar">{sidebarContent}</aside>

        <main id="main" tabIndex={-1} className="docs-main">
          <div className="docs-breadcrumb">
            <span>{ui.title}</span>
            {currentSection && (
              <>
                <span aria-hidden="true">/</span>
                <span>{currentSection.title}</span>
              </>
            )}
          </div>

          <h1 className="docs-title">{current.title}</h1>

          <article
            className="docs-prose"
            dangerouslySetInnerHTML={{ __html: current.html }}
          />

          <div className="docs-meta-bar">
            <a
              className="docs-edit-link"
              href={current.editUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink size={14} aria-hidden="true" />
              {ui.editPage}
            </a>
            <a className="docs-help-link" href={externalLinks.community}>
              <MessageSquare size={14} aria-hidden="true" />
              {ui.needHelp} {ui.communityLink}
            </a>
          </div>

          {(prev || next) && (
            <nav className="docs-pager" aria-label="Pagination">
              {prev ? (
                <a href={prev.href} className="docs-pager-card docs-pager-prev">
                  <span className="docs-pager-label">
                    <ArrowLeft size={14} aria-hidden="true" />
                    {ui.previous}
                  </span>
                  <span className="docs-pager-title">{prev.title}</span>
                </a>
              ) : (
                <span />
              )}
              {next && (
                <a href={next.href} className="docs-pager-card docs-pager-next">
                  <span className="docs-pager-label">
                    {ui.next}
                    <ArrowRight size={14} aria-hidden="true" />
                  </span>
                  <span className="docs-pager-title">{next.title}</span>
                </a>
              )}
            </nav>
          )}
        </main>

        <aside className="docs-toc" aria-label={ui.onThisPage}>
          {current.headings.length > 0 && (
            <div className="docs-toc-inner">
              <div className="docs-toc-title">{ui.onThisPage}</div>
              <ul>
                {current.headings.map((h) => (
                  <li key={h.id} className={h.level === 3 ? "docs-toc-sub" : undefined}>
                    <a
                      href={`#${h.id}`}
                      className={activeId === h.id ? "docs-toc-link is-active" : "docs-toc-link"}
                    >
                      {h.text}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
