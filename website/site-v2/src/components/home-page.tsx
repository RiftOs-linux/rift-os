import Image from "next/image";
import {
  AppWindow,
  ArrowRight,
  BookOpen,
  Check,
  Code2,
  Download,
  LayoutGrid,
  MessageSquare,
  Minus,
  RefreshCw,
  ShieldCheck,
  Users,
} from "lucide-react";
import { messages } from "@/content/messages";
import { externalLinks, pageHref, type Locale } from "@/lib/locales";
import { ButtonLink, Eyebrow } from "./ui";
import { StructuredData } from "./structured-data";
import { HomeReviews } from "./reviews/home-reviews";
import { DiscordCard } from "./discord-card";
import { SiteStats } from "./site-stats";

const whyIcons = [LayoutGrid, AppWindow, RefreshCw, ShieldCheck];

export function HomePage({ locale }: { locale: Locale }) {
  const t = messages[locale];
  const notInRiftHref = locale === "en" ? "/en/docs/not-in-rift/" : "/docs/pas-dans-rift/";
  const installDocHref = locale === "en" ? "/en/docs/installing/" : "/docs/installer/";

  return (
    <main id="main" tabIndex={-1}>
      <StructuredData locale={locale} />

      <section className="hero container" aria-labelledby="hero-title">
        <div className="hero-stack">
          <h1 id="hero-title">{t.hero.title}</h1>
          <p className="hero-lead">{t.hero.body}</p>
          <div className="hero-actions">
            <ButtonLink href={pageHref("download", locale)}>
              <Download size={18} aria-hidden="true" />
              {t.download}
            </ButtonLink>
            <ButtonLink variant="secondary" href={pageHref("docs", locale)}>
              <BookOpen size={17} aria-hidden="true" />
              {t.hero.docsCta}
            </ButtonLink>
            <a className="text-link" href={pageHref("whatsNew", locale)}>
              {t.hero.whatsNewCta}
            </a>
          </div>
          <p className="hero-note">{t.hero.note}</p>
          <SiteStats locale={locale} />
        </div>

        <figure className="hero-shot">
          <div className="screenshot-frame">
            <Image
              className="desktop-image"
              src={`/assets/shots/desktop-${locale}-1600.webp`}
              alt={t.hero.shotAlt}
              width={1600}
              height={1000}
              priority
              sizes="(max-width: 800px) 94vw, 1120px"
            />
          </div>
          <figcaption className="hero-shot-caption">{t.hero.shotCaption}</figcaption>
        </figure>
      </section>

      <section id="why" className="why-section container" aria-labelledby="why-title">
        <div className="section-head">
          <Eyebrow>{t.why.eyebrow}</Eyebrow>
          <h2 id="why-title">{t.why.title}</h2>
        </div>
        <div className="why-grid">
          {t.why.items.map((item, idx) => {
            const Icon = whyIcons[idx];
            return (
              <article className="why-card" key={item.href}>
                <div className="why-card-head">
                  <Icon size={20} strokeWidth={1.75} aria-hidden="true" />
                  <h3>{item.title}</h3>
                </div>
                <p>{item.body}</p>
                <a className="card-link" href={item.href}>
                  {item.link}
                  <ArrowRight size={15} aria-hidden="true" />
                </a>
              </article>
            );
          })}
        </div>
      </section>

      <section id="fit" className="fit-section" aria-labelledby="fit-title">
        <div className="container">
          <div className="section-head">
            <Eyebrow>{t.fit.eyebrow}</Eyebrow>
            <h2 id="fit-title">{t.fit.title}</h2>
            <p className="section-sub">{t.fit.intro}</p>
          </div>
          <div className="fit-grid">
            <div className="fit-column fit-good">
              <h3>{t.fit.goodTitle}</h3>
              <ul>
                {t.fit.good.map((line) => (
                  <li key={line}>
                    <Check size={18} aria-hidden="true" className="fit-icon-good" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="fit-column fit-elsewhere">
              <h3>{t.fit.elsewhereTitle}</h3>
              <ul>
                {t.fit.elsewhere.map((line) => (
                  <li key={line}>
                    <Minus size={18} aria-hidden="true" className="fit-icon-other" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <div className="fit-footer">
            <a className="card-link" href={notInRiftHref}>
              {t.fit.docsLink}
              <ArrowRight size={15} aria-hidden="true" />
            </a>
          </div>
        </div>
      </section>

      <HomeReviews locale={locale} />

      <section className="community-section" aria-labelledby="community-title">
        <div className="container community-grid">
          <div>
            <Eyebrow>{t.community.eyebrow}</Eyebrow>
            <h2 id="community-title">{t.community.title}</h2>
            <DiscordCard locale={locale} />
          </div>
          <div className="community-copy">
            <p>{t.community.body}</p>
            <div className="community-actions">
              <ButtonLink href={externalLinks.community}>
                <MessageSquare size={17} aria-hidden="true" />
                {t.community.openCommunity}
              </ButtonLink>
              <ButtonLink variant="secondary" href={pageHref("join", locale)}>
                {t.community.contribute}
              </ButtonLink>
              <ButtonLink variant="secondary" href={pageHref("team", locale)}>
                <Users size={16} aria-hidden="true" />
                {t.community.team}
              </ButtonLink>
            </div>
            <a className="source-link" href={externalLinks.github}>
              <Code2 size={17} aria-hidden="true" />
              {t.community.source}
            </a>
          </div>
        </div>
      </section>

      <section className="start-section container" aria-labelledby="start-title">
        <div>
          <Eyebrow>{t.start.eyebrow}</Eyebrow>
          <h2 id="start-title">{t.start.title}</h2>
          <p>{t.start.body}</p>
        </div>
        <div className="start-actions">
          <ButtonLink href={pageHref("download", locale)}>
            <Download size={19} aria-hidden="true" />
            {t.download}
            <span className="button-version">2.0</span>
          </ButtonLink>
          <a className="text-link" href={installDocHref}>
            {t.start.guide}
          </a>
        </div>
      </section>
    </main>
  );
}
