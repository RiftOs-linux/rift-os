export const locales = {
  fr: { name: "Français", home: "/", og: "fr_FR" },
  en: { name: "English", home: "/en/", og: "en_GB" },
} as const;

export type Locale = keyof typeof locales;

export const plannedLocales = { nb: "Norsk bokmål", sv: "Svenska" } as const;

export const routes = {
  docs: { fr: "/docs/", en: "/en/docs/" },
  desktop: { fr: "/bureau/", en: "/en/desktop/" },
  windows: { fr: "/programmes-windows/", en: "/en/windows-programs/" },
  games: { fr: "/jeux/", en: "/en/games/" },
  updates: { fr: "/mises-a-jour/", en: "/en/updates/" },
  security: { fr: "/securite/", en: "/en/security/" },
  hardware: { fr: "/materiel/", en: "/en/hardware/" },
  install: { fr: "/installer/", en: "/en/install/" },
  download: { fr: "/telecharger/", en: "/en/download/" },
  releases: { fr: "/versions/", en: "/en/releases/" },
  team: { fr: "/equipe/", en: "/en/team/" },
  community: { fr: "/communaute/", en: "/en/community/" },
  join: { fr: "/rejoindre/", en: "/en/join/" },
  source: { fr: "/code-source/", en: "/en/source/" },
  about: { fr: "/a-propos/", en: "/en/about/" },
  whatsNew: { fr: "/nouveautes/", en: "/en/whats-new/" },
  reviews: { fr: "/#avis", en: "/en/#reviews" },
  questions: { fr: "/questions/", en: "/en/questions/" },
  privacy: { fr: "/confidentialite/", en: "/en/privacy/" },
  legal: { fr: "/mentions-legales/", en: "/en/legal/" },
  licenses: { fr: "/licences/", en: "/en/licenses/" },
} satisfies Record<string, Record<Locale, string>>;

export type PageKey = keyof typeof routes;
export const pageHref = (page: PageKey, locale: Locale) => routes[page][locale];

/** Id of the reviews section on each home page; the old pages redirect to it. */
export const reviewsAnchor = { fr: "avis", en: "reviews" } satisfies Record<Locale, string>;
/** Where sign-in comes back to: the backend refuses a "#" in the path, and these old pages redirect to the section. */
export const reviewsReturn = { fr: "/avis/", en: "/en/reviews/" } satisfies Record<Locale, string>;

export const externalLinks = {
  community: "https://community.rift.example",
  discord: "https://discord.gg/rift",
  github: "https://github.com/RiftOs-linux",
  youtube: "https://www.youtube.com/@rift",
  tiktok: "https://www.tiktok.com/@rift",
};
