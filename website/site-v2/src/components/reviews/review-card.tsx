"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import { X } from "lucide-react";
import { reviewMessages } from "@/content/reviews";
import type { Locale } from "@/lib/locales";
import { Stars } from "./stars";

export type Review = { name: string; stars: number; text: string; date: string };

export const intlLocale = (locale: Locale) => (locale === "fr" ? "fr-CA" : "en-GB");

function formatDate(date: string, locale: Locale) {
  const d = new Date(`${date}T00:00:00Z`);
  if (Number.isNaN(d.getTime())) return date;
  return new Intl.DateTimeFormat(intlLocale(locale), { dateStyle: "long", timeZone: "UTC" }).format(d);
}

function hueOf(name: string) {
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.codePointAt(0)!) % 360;
  return h;
}

function initialOf(name: string) {
  const letter = name.match(/\p{L}|\p{N}/u)?.[0] ?? "?";
  return letter.toLocaleUpperCase();
}

function Author({ review, locale }: { review: Review; locale: Locale }) {
  const avatarStyle = { "--avatar-hue": hueOf(review.name) } as CSSProperties;
  return (
    <div className="review-author">
      <span className="review-avatar" style={avatarStyle} aria-hidden="true">{initialOf(review.name)}</span>
      <span className="review-author-text">
        <strong>{review.name}</strong>
        <time dateTime={review.date}>{formatDate(review.date, locale)}</time>
      </span>
    </div>
  );
}

/** Blank lines between paragraphs only waste the few clamped lines; the dialog shows the text exactly as written. */
const preview = (text: string) => text.replace(/\n\s*\n+/g, "\n");

/** Text clamped to a few lines; when it is cut, "Show more" (stretched over the whole card) opens the full review. */
export function ReviewCard({ review, locale, onOpen }: {
  review: Review; locale: Locale; onOpen: (review: Review, opener: HTMLElement) => void;
}) {
  const t = reviewMessages[locale];
  const textRef = useRef<HTMLParagraphElement>(null);
  const [clamped, setClamped] = useState(false);

  useEffect(() => {
    const el = textRef.current;
    if (!el) return;
    const check = () => setClamped(el.scrollHeight > el.clientHeight + 1);
    check();
    const observer = new ResizeObserver(check);
    observer.observe(el);
    return () => observer.disconnect();
  }, [review.text]);

  return (
    <li className={clamped ? "review-card is-clamped" : "review-card"}>
      <Stars n={review.stars} label={t.outOf(review.stars)} />
      <p ref={textRef} className="review-text">{preview(review.text)}</p>
      {clamped && (
        <button type="button" className="review-show-more" onClick={(e) => onOpen(review, e.currentTarget)}>
          {t.showMore}
          <span className="sr-only"> ({t.reviewBy(review.name)})</span>
        </button>
      )}
      <Author review={review} locale={locale} />
    </li>
  );
}

const DIALOG_TITLE = "review-dialog-title";

/** Native modal dialog: the page behind is inert (focus stays inside), Esc and the close button close it. */
export function ReviewDialog({ review, locale, onClose }: {
  review: Review | null; locale: Locale; onClose: () => void;
}) {
  const t = reviewMessages[locale];
  const ref = useRef<HTMLDialogElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!review || !dialog || dialog.open) return;
    dialog.showModal();
    closeRef.current?.focus();
  }, [review]);

  return (
    <dialog
      ref={ref}
      className="review-dialog"
      aria-labelledby={DIALOG_TITLE}
      onClose={onClose}
      onClick={(e) => { if (e.target === e.currentTarget) e.currentTarget.close(); }}
    >
      {review && (
        <div className="review-dialog-body">
          <div className="review-dialog-head">
            <h3 id={DIALOG_TITLE}>{t.reviewBy(review.name)}</h3>
            <button ref={closeRef} type="button" className="review-dialog-close" aria-label={t.close} onClick={() => ref.current?.close()}>
              <X size={20} aria-hidden="true" />
            </button>
          </div>
          <Stars n={review.stars} label={t.outOf(review.stars)} />
          <p className="review-text review-text-full">{review.text}</p>
          <Author review={review} locale={locale} />
        </div>
      )}
    </dialog>
  );
}
