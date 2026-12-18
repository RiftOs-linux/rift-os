"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { FileText, Search, X } from "lucide-react";
import type { DocSearchItem } from "@/lib/docs";

type DocsSearchProps = {
  items: DocSearchItem[];
  labels: {
    button: string;
    placeholder: string;
    empty: string;
    hint: string;
    close: string;
  };
};

function makeExcerpt(text: string, query: string): string {
  if (!query) return text.slice(0, 120);
  const idx = text.toLowerCase().indexOf(query.toLowerCase());
  if (idx === -1) return text.slice(0, 120);
  const start = Math.max(0, idx - 40);
  const end = Math.min(text.length, idx + query.length + 90);
  return `${start > 0 ? "…" : ""}${text.slice(start, end)}${end < text.length ? "…" : ""}`;
}

export function DocsSearch({ items, labels }: DocsSearchProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const close = () => dialogRef.current?.close();

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        if (dialogRef.current?.open) dialogRef.current.close();
        else setOpen(true);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  /** Native modal dialog: the page behind is inert, Esc closes it and focus returns to the opener. */
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!open || !dialog || dialog.open) return;
    dialog.showModal();
    inputRef.current?.focus();
  }, [open]);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items.slice(0, 8);
    const terms = q.split(/\s+/).filter(Boolean);
    return items
      .map((item) => {
        const hayTitle = item.title.toLowerCase();
        const haySection = item.sectionTitle.toLowerCase();
        const hayHeadings = item.headings.join(" ").toLowerCase();
        const hayBody = item.snippet.toLowerCase();
        let score = 0;
        for (const term of terms) {
          if (hayTitle.includes(term)) score += 10;
          else if (hayHeadings.includes(term)) score += 6;
          else if (haySection.includes(term)) score += 4;
          else if (hayBody.includes(term)) score += 2;
          else return null;
        }
        return { item, score };
      })
      .filter((entry): entry is { item: DocSearchItem; score: number } => entry !== null)
      .sort((a, b) => b.score - a.score)
      .slice(0, 10)
      .map((entry) => entry.item);
  }, [items, query]);

  return (
    <>
      <button
        type="button"
        className="search-trigger"
        onClick={() => setOpen(true)}
        aria-label={labels.button}
      >
        <Search size={15} aria-hidden="true" />
        <span className="search-trigger-text">{labels.button}</span>
        <kbd className="search-kbd">Ctrl K</kbd>
      </button>

      {open && (
        <dialog
          ref={dialogRef}
          className="search-backdrop"
          aria-label={labels.button}
          onClose={() => setOpen(false)}
          onClick={(e) => {
            if (e.target === e.currentTarget) close();
          }}
        >
          <div className="search-modal">
            <div className="search-input-row">
              <Search size={18} aria-hidden="true" className="search-icon" />
              <input
                ref={inputRef}
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={labels.placeholder}
                className="search-input"
              />
              <button
                type="button"
                className="icon-button"
                onClick={close}
                aria-label={labels.close}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <div className="search-results">
              {!query.trim() && <p className="search-hint">{labels.hint}</p>}
              {results.length === 0 ? (
                <p className="search-empty">{labels.empty}</p>
              ) : (
                <ul>
                  {results.map((item) => (
                    <li key={item.href}>
                      <a
                        href={item.href}
                        className="search-result-link"
                        onClick={close}
                      >
                        <FileText size={16} aria-hidden="true" className="search-result-icon" />
                        <div>
                          <div className="search-result-meta">{item.sectionTitle}</div>
                          <div className="search-result-title">{item.title}</div>
                          <div className="search-result-snippet">
                            {makeExcerpt(item.description || item.snippet, query.trim())}
                          </div>
                        </div>
                      </a>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </dialog>
      )}
    </>
  );
}
