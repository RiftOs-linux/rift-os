"use client";

import { useState, type FormEvent } from "react";
import { reviewMessages } from "@/content/reviews";
import { messages } from "@/content/messages";
import type { Locale } from "@/lib/locales";
import { signOut, type Account } from "./use-account";

const MIN_TEXT = 20;
const MAX_TEXT = 1000;

type Props = {
  locale: Locale;
  account: Account;
  onAccount: (a: Account) => void;
  onSaved: () => void;
};

/** Write, edit or delete the review of the signed-in Rift account. */
export function ReviewForm({ locale, account, onAccount, onSaved }: Props) {
  const t = reviewMessages[locale];
  const nav = messages[locale].nav;
  const [stars, setStars] = useState(account.review?.stars ?? 5);
  const [text, setText] = useState(account.review?.text ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const outOf = t.outOf;

  async function send(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null); setDone(false);
    try {
      const r = await fetch("/api/reviews", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ stars, text }),
      });
      const d = await r.json();
      if (!d.ok) { setError(t.errors[d.error] ?? t.errors.other); return; }
      onAccount({ ...account, review: d.review });
      setDone(true);
      onSaved();
    } catch {
      setError(t.errors.other);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true); setError(null); setDone(false);
    try {
      const r = await fetch("/api/reviews/delete", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: "{}",
      });
      if (!r.ok) { setError(t.errors.other); return; }
      onAccount({ ...account, review: null });
      setText(""); setStars(5);
      onSaved();
    } catch {
      setError(t.errors.other);
    } finally {
      setBusy(false);
    }
  }

  const length = text.trim().length;
  return (
    <form onSubmit={send} className="reviews-form">
      {account.review && (
        <p className="reviews-state">{t.yours} {t.states[account.review.state] ?? ""}</p>
      )}
      <fieldset>
        <legend>{t.stars}</legend>
        <div className="reviews-star-pick">
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n} className={n <= stars ? "on" : ""}>
              <input type="radio" name="stars" value={n} checked={stars === n} onChange={() => setStars(n)} />
              <span aria-hidden="true">★</span><span className="sr-only">{outOf(n)}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <label className="reviews-text">
        <span>{t.text}</span>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          minLength={MIN_TEXT}
          maxLength={MAX_TEXT}
          rows={5}
          required
          aria-describedby="review-text-help"
        />
        <small id="review-text-help">{t.textHelp} ({length}/{MAX_TEXT})</small>
      </label>
      {error && <p className="reviews-error" role="alert">{error}</p>}
      {done && <p className="reviews-done" role="status">{t.sent}</p>}
      <div className="reviews-actions">
        <button type="submit" className="account-cta" disabled={busy}>{busy ? t.sending : t.send}</button>
        {account.review && (
          <button type="button" className="account-link" onClick={remove} disabled={busy}>{t.delete}</button>
        )}
        <button type="button" className="account-link" onClick={signOut}>
          {nav.signOut} <span className="account-name">({account.name})</span>
        </button>
      </div>
    </form>
  );
}
