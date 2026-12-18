"use client";

import { Globe2 } from "lucide-react";
import { usePathname } from "next/navigation";
import legacyLanguages from "@/content/legacy-languages.json";
import { getDocTwinHref } from "@/lib/docs";
import { locales, routes, type Locale } from "@/lib/locales";

export function LanguageLink({ locale, label }: { locale: Locale; label: string }) {
  const pathname = usePathname();
  const other = locale === "fr" ? "en" : "fr";
  const normalizedPath = pathname.endsWith("/") ? pathname : `${pathname}/`;
  const docTwin = getDocTwinHref(locale, normalizedPath);
  const localizedRoute = Object.values(routes).find((route) => route[locale] === normalizedPath);
  const href = docTwin ?? localizedRoute?.[other] ?? (legacyLanguages as Record<string, string>)[normalizedPath] ?? locales[other].home;

  const rememberLanguage = () => {
    try { localStorage.setItem("rift-lang", other); } catch {}
  };

  return (
    <a
      className="language-link"
      href={href}
      hrefLang={other}
      lang={other}
      data-set-lang={other}
      aria-label={`${label} : ${locales[other].name}`}
      onClick={rememberLanguage}
      onAuxClick={rememberLanguage}
    >
      <Globe2 size={16} aria-hidden="true" />{other.toUpperCase()}
    </a>
  );
}
