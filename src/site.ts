// Les réglages du site : tout se change ici.
import type { Lang } from './format';
import saisons from './data/saisons.json';
export type { Lang } from './format';

export const NOM = 'Extra Pass';
export const GOOGLE = ''; // code de validation Search Console (la valeur de « content »)
export const LANGUES: Lang[] = ['en', 'fr']; // l'anglais est à la racine, le français sous /fr/

// Chaque page et son adresse dans les deux langues (sans le / du début).
// Les anciennes adresses françaises sont redirigées vers /fr/ dans astro.config.mjs.
export const ROUTES = {
  accueil: { en: '', fr: 'fr/' },
  glossaire: { en: 'glossary/', fr: 'fr/glossaire/' },
  'true-shooting': { en: 'glossary/true-shooting/', fr: 'fr/glossaire/true-shooting/' },
  analyses: { en: 'analysis/', fr: 'fr/analyses/' },
  'mi-distance': { en: 'analysis/midrange-shot/', fr: 'fr/analyses/tir-mi-distance/' },
  legal: { en: 'legal/', fr: 'fr/mentions-legales/' },
} as const;
export type Page = keyof typeof ROUTES;

const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const lien = (chemin = '') => base + chemin;
export const adresse = (page: Page, lang: Lang) => lien(ROUTES[page][lang]);

// Textes communs à toutes les pages.
export const TEXTES = {
  fr: {
    saut: 'Aller au contenu',
    rubriques: 'Rubriques',
    glossaire: 'Glossaire',
    analyses: 'Analyses',
    langue: 'Langue',
    nomLangue: 'Français',
    sousTitre: 'glossaire, calculateurs et analyses NBA',
    source: 'Source des statistiques :',
    independant: 'Site indépendant, sans lien avec la NBA.',
    legal: 'Mentions légales',
    image: 'partage.png',
    imageAlt: 'Le tir à mi-distance disparaît : la part des tirs NBA pris à mi-distance',
    locale: 'fr_FR',
  },
  en: {
    saut: 'Skip to content',
    rubriques: 'Sections',
    glossaire: 'Glossary',
    analyses: 'Analysis',
    langue: 'Language',
    nomLangue: 'English',
    sousTitre: 'NBA stats glossary, calculators and analysis',
    source: 'Stats source:',
    independant: 'Independent site, not affiliated with the NBA.',
    legal: 'Legal notice',
    image: 'share.png',
    imageAlt: 'The midrange shot is disappearing: share of NBA shots taken from midrange',
    locale: 'en_US',
  },
};

// Ajoute une ligne ici (et la page dans les deux langues) pour qu'elle apparaisse dans l'accueil et les rubriques.
export const PAGES: { page: Page; rubrique: 'glossaire' | 'analyses'; titre: Record<Lang, string>; resume: Record<Lang, string> }[] = [
  {
    page: 'true-shooting',
    rubrique: 'glossaire',
    titre: { fr: 'True Shooting (TS%)', en: 'True Shooting (TS%)' },
    resume: {
      fr: 'L’efficacité au tir, lancers francs compris. Avec un calculateur pour mesurer la tienne.',
      en: 'Shooting efficiency that counts free throws too. Comes with a calculator to check your own.',
    },
  },
  {
    page: 'mi-distance',
    rubrique: 'analyses',
    titre: { fr: 'Pourquoi le tir à mi-distance a presque disparu de la NBA', en: 'Why the Midrange Shot Has Nearly Vanished from the NBA' },
    resume: {
      fr: `Les tirs de ${saisons.length} saisons : qui a abandonné la mi-distance, et qui la garde encore en vie.`,
      en: `Every shot from ${saisons.length} seasons: who gave up on the midrange, and who’s still keeping it alive.`,
    },
  },
];
