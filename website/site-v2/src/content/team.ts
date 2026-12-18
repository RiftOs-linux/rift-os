import type { Locale } from "@/lib/locales";

type TeamMessages = {
  title: string;
  description: string;
  heading: string;
  intro: string;
  categories: Record<"team" | "moderators" | "developers" | "translators" | "contributors" | "testers", string>;
  states: Record<"not-configured" | "unavailable" | "empty" | "loading", { title: string; body: string }>;
};

export const teamMessages = {
  fr: {
    title: "Équipe · Rift OS",
    description: "Les personnes qui contribuent au développement, aux traductions et à la communauté de Rift OS.",
    heading: "L’équipe de Rift OS",
    intro: "Les personnes qui développent Rift, le traduisent et animent sa communauté.",
    categories: {
      team: "Équipe", moderators: "Modération", developers: "Développement",
      translators: "Traduction", contributors: "Contributions", testers: "Tests",
    },
    states: {
      "not-configured": { title: "L’annuaire de l’équipe arrive bientôt", body: "Les membres de l’équipe et leurs rôles seront présentés ici lorsque l’annuaire sera disponible." },
      unavailable: { title: "L’annuaire est momentanément indisponible", body: "Nous ne pouvons pas charger la liste de l’équipe pour le moment. Réessayez en rechargeant la page un peu plus tard." },
      empty: { title: "Aucun membre à afficher pour le moment", body: "L’annuaire est disponible, mais aucun profil n’a encore été publié." },
      loading: { title: "Chargement de l’équipe…", body: "Récupération de la liste des membres et de leurs rôles." },
    },
  },
  en: {
    title: "Team · Rift OS",
    description: "The people contributing to Rift OS development, translations and community.",
    heading: "The Rift OS team",
    intro: "The people developing Rift, translating it and looking after its community.",
    categories: {
      team: "Team", moderators: "Moderators", developers: "Developers",
      translators: "Translators", contributors: "Contributors", testers: "Testers",
    },
    states: {
      "not-configured": { title: "Team directory coming soon", body: "Team members and their roles will be listed here when the directory is available." },
      unavailable: { title: "The directory is temporarily unavailable", body: "We couldn’t load the team list right now. Please reload the page to try again a little later." },
      empty: { title: "No team members to display yet", body: "The directory is available, but no profiles have been published yet." },
      loading: { title: "Loading the team…", body: "Fetching the list of members and their roles." },
    },
  },
} satisfies Record<Locale, TeamMessages>;
