import type { Locale } from "@/lib/locales";

export const reviewMessages: Record<Locale, {
  eyebrow: string; heading: string; intro: string;
  outOf: (n: number) => string; count: (n: number) => string;
  none: string; noneHint: string; loading: string; failed: string;
  showAll: (n: number) => string; showLess: string;
  showMore: string; readReview: (name: string) => string; reviewBy: (name: string) => string;
  writeCta: string; editCta: string; createAccount: string; accountNote: string; close: string;
  yours: string; write: string; edit: string; stars: string; text: string; textHelp: string;
  send: string; sending: string; sent: string; delete: string;
  states: Record<string, string>; errors: Record<string, string>;
}> = {
  fr: {
    eyebrow: "Avis",
    heading: "Ce qu'en disent les personnes qui l'utilisent.",
    intro: "Des avis laissés avec un compte Rift et vérifiés avant d'être publiés. Un avis par compte, modifiable à tout moment.",
    outOf: (n) => `${n} sur 5`,
    count: (n) => (n > 1 ? `${n} avis publiés` : `${n} avis publié`),
    none: "Pas encore d'avis publié.",
    noneHint: "Vous utilisez Rift OS ? Votre avis peut être le premier.",
    loading: "Chargement des avis…",
    failed: "Les avis ne se chargent pas pour le moment. Réessayez dans un instant.",
    showAll: (n) => `Voir les ${n} avis`,
    showLess: "Afficher moins",
    showMore: "Afficher plus",
    readReview: (name) => `Lire tout l'avis de ${name}`,
    reviewBy: (name) => `Avis de ${name}`,
    writeCta: "Laisser un avis",
    editCta: "Modifier mon avis",
    createAccount: "Créer un compte Rift",
    accountNote: "Il faut un compte Rift. Ni votre courriel ni votre adresse IP ne sont gardés avec l'avis.",
    close: "Fermer",
    yours: "Votre avis :",
    write: "Laisser un avis",
    edit: "Modifier mon avis",
    stars: "Note",
    text: "Votre avis",
    textHelp: "20 à 1000 caractères. Restez poli, sans lien ni coordonnées.",
    send: "Envoyer",
    sending: "Envoi…",
    sent: "Merci ! Votre avis est enregistré.",
    delete: "Supprimer mon avis",
    states: {
      pending: "En attente de vérification.",
      published: "Publié.",
      rejected: "Refusé : il n'apparaît pas sur le site.",
    },
    errors: {
      text: "Le texte doit faire entre 20 et 1000 caractères.",
      stars: "Choisissez une note de 1 à 5.",
      limited: "Trop d'envois pour le moment. Réessayez plus tard.",
      signin: "Votre session a expiré. Reconnectez-vous.",
      other: "L'envoi n'a pas fonctionné. Réessayez.",
    },
  },
  en: {
    eyebrow: "Reviews",
    heading: "What people who use it say.",
    intro: "Reviews left with a Rift account and checked before they are published. One review per account, which you can change at any time.",
    outOf: (n) => `${n} out of 5`,
    count: (n) => (n > 1 ? `${n} published reviews` : `${n} published review`),
    none: "No review published yet.",
    noneHint: "Using Rift OS? Yours can be the first.",
    loading: "Loading reviews…",
    failed: "The reviews cannot be loaded right now. Try again in a moment.",
    showAll: (n) => `See all ${n} reviews`,
    showLess: "Show less",
    showMore: "Show more",
    readReview: (name) => `Read the full review by ${name}`,
    reviewBy: (name) => `Review by ${name}`,
    writeCta: "Write a review",
    editCta: "Edit my review",
    createAccount: "Create a Rift account",
    accountNote: "You need a Rift account. Neither your email nor your IP address is kept with the review.",
    close: "Close",
    yours: "Your review:",
    write: "Write a review",
    edit: "Edit my review",
    stars: "Rating",
    text: "Your review",
    textHelp: "20 to 1000 characters. Keep it polite, no links or contact details.",
    send: "Send",
    sending: "Sending…",
    sent: "Thank you! Your review is saved.",
    delete: "Delete my review",
    states: {
      pending: "Waiting to be checked.",
      published: "Published.",
      rejected: "Refused: it does not show on the site.",
    },
    errors: {
      text: "The text must be 20 to 1000 characters long.",
      stars: "Pick a rating from 1 to 5.",
      limited: "Too many sends for now. Try again later.",
      signin: "Your session expired. Sign in again.",
      other: "Sending did not work. Try again.",
    },
  },
};
