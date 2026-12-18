import { connection } from "next/server";
import { Suspense } from "react";
import { messages } from "@/content/messages";
import { getSiteStats } from "@/lib/site-stats";
import type { Locale } from "@/lib/locales";

async function LiveStats({ locale }: { locale: Locale }) {
  await connection(); // per visit: the numbers follow stats.json instead of staying those of the build
  const stats = await getSiteStats();
  if (!stats) return null;
  const t = messages[locale].stats;
  const format = new Intl.NumberFormat(locale === "fr" ? "fr-CA" : "en-CA").format;
  return (
    <>
      <p className="hero-stats">
        <span>
          <strong>{format(stats.downloads)}</strong> {t.downloads}
        </span>
        <span>
          <strong>{format(stats.pcs)}</strong> {t.pcs}
        </span>
      </p>
      <p className="hero-stats-note">{t.note}</p>
    </>
  );
}

/** Downloads and PCs running Rift, from stats.json; nothing while loading or when unavailable. */
export function SiteStats({ locale }: { locale: Locale }) {
  return (
    <Suspense fallback={null}>
      <LiveStats locale={locale} />
    </Suspense>
  );
}
