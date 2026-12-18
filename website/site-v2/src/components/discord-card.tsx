import { Suspense } from "react";
import { ArrowUpRight } from "lucide-react";
import { messages } from "@/content/messages";
import { getDiscordCounts, type DiscordCounts } from "@/lib/discord";
import { externalLinks, type Locale } from "@/lib/locales";
import { DiscordIcon } from "./ui";

function Counts({ counts, locale }: { counts: DiscordCounts; locale: Locale }) {
  const t = messages[locale].discord;
  const format = new Intl.NumberFormat(locale === "fr" ? "fr-CA" : "en-CA").format;
  return (
    <p className="discord-counts">
      <span>
        <strong>{format(counts.members)}</strong> {t.members}
      </span>
      <span className="discord-online">
        <span className="discord-dot" aria-hidden="true" />
        <strong>{format(counts.online)}</strong> {t.online}
      </span>
    </p>
  );
}

function Card({ counts, locale }: { counts: DiscordCounts | null; locale: Locale }) {
  const t = messages[locale].discord;
  return (
    <div className="discord-card">
      <div className="discord-card-head">
        <span className="discord-badge">
          <DiscordIcon size={22} />
        </span>
        <h3>{t.title}</h3>
      </div>
      <p className="discord-body">{t.body}</p>
      {counts && <Counts counts={counts} locale={locale} />}
      <a className="button button-discord" href={externalLinks.discord} target="_blank" rel="noopener noreferrer">
        <DiscordIcon size={18} />
        {t.join}
        <ArrowUpRight size={16} aria-hidden="true" />
        <span className="visually-hidden"> {t.newTab}</span>
      </a>
      <p className="discord-videos">
        {t.videos}{" "}
        <a href={externalLinks.youtube} target="_blank" rel="noopener noreferrer">
          YouTube<span className="visually-hidden"> {t.newTab}</span>
        </a>
        {" · "}
        <a href={externalLinks.tiktok} target="_blank" rel="noopener noreferrer">
          TikTok<span className="visually-hidden"> {t.newTab}</span>
        </a>
      </p>
    </div>
  );
}

async function LiveCard({ locale }: { locale: Locale }) {
  return <Card counts={await getDiscordCounts()} locale={locale} />;
}

export function DiscordCard({ locale }: { locale: Locale }) {
  return (
    <Suspense fallback={<Card counts={null} locale={locale} />}>
      <LiveCard locale={locale} />
    </Suspense>
  );
}
