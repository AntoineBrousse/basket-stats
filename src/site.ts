// Les réglages du site : tout se change ici.
import type { Lang } from './format';
import efg from './data/efg.json';
import per from './data/per.json';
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
  efg: { en: 'glossary/effective-field-goal/', fr: 'fr/glossaire/efg/' },
  per: { en: 'glossary/player-efficiency-rating/', fr: 'fr/glossaire/per/' },
  analyses: { en: 'analysis/', fr: 'fr/analyses/' },
  'mi-distance': { en: 'analysis/midrange-shot/', fr: 'fr/analyses/tir-mi-distance/' },
  jeu: { en: 'game/', fr: 'fr/jeu/' },
  portrait: { en: 'game/portrait/', fr: 'fr/jeu/portrait/' },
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
    jeu: 'Jeux',
    langue: 'Langue',
    nomLangue: 'Français',
    sousTitre: 'glossaire, calculateurs et analyses NBA',
    source: 'Source des statistiques :',
    independant: 'Site indépendant, sans lien avec la NBA.',
    legal: 'Mentions légales',
    continuer: 'Continuer',
    image: 'partage.png',
    imageAlt: 'Le tir à mi-distance disparaît : la part des tirs NBA pris à mi-distance',
    locale: 'fr_FR',
  },
  en: {
    saut: 'Skip to content',
    rubriques: 'Sections',
    glossaire: 'Glossary',
    analyses: 'Analysis',
    jeu: 'Games',
    langue: 'Language',
    nomLangue: 'English',
    sousTitre: 'NBA stats glossary, calculators and analysis',
    source: 'Stats source:',
    independant: 'Independent site, not affiliated with the NBA.',
    legal: 'Legal notice',
    continuer: 'Keep going',
    image: 'share.png',
    imageAlt: 'The midrange shot is disappearing: share of NBA shots taken from midrange',
    locale: 'en_US',
  },
};

export type Rubrique = 'jeu' | 'glossaire' | 'analyses';
export interface EntreePage {
  page: Page;
  rubrique: Rubrique;
  titre: Record<Lang, string>;
  resume: Record<Lang, string>;
  moyenne?: { valeur: number; saison: string; pourcentage?: boolean }; // glossaire : la moyenne NBA de la stat
  date?: string; // analyses : la plus récente passe en premier, en grand
  couverture?: string; // analyses : public/couvertures/<couverture>-<lang>.png
}

// Ajoute une ligne ici (et la page dans les deux langues) pour qu'elle apparaisse dans l'accueil et les rubriques.
export const PAGES: EntreePage[] = [
  {
    page: 'jeu',
    rubrique: 'jeu',
    titre: { fr: 'Le Profil, le jeu quotidien', en: 'The Stat Sheet, the daily game' },
    resume: {
      fr: 'Un joueur et une saison cachés, six indices statistiques. Moins tu en ouvres, mieux c’est.',
      en: 'A hidden player and season, six stat clues. The fewer you open, the better.',
    },
  },
  {
    page: 'portrait',
    rubrique: 'jeu',
    titre: { fr: 'Le Portrait, la grille quotidienne', en: 'The Portrait, the daily grid' },
    resume: {
      fr: 'Un joueur NBA caché, une grille d’attributs colorée. Propose des noms et trouve-le.',
      en: 'A hidden NBA player and a colored attribute grid. Guess names and find him.',
    },
  },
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
    page: 'efg',
    rubrique: 'glossaire',
    titre: { fr: 'Effective Field Goal (eFG%)', en: 'Effective Field Goal (eFG%)' },
    resume: {
      fr: 'L’efficacité au tir qui donne aux 3 points leur vraie valeur, sans les lancers francs.',
      en: 'Shooting efficiency that gives 3-pointers their true weight, without free throws.',
    },
    moyenne: { valeur: efg.reperes.moyenne, saison: efg.saison, pourcentage: true },
  },
  {
    page: 'per',
    rubrique: 'glossaire',
    titre: { fr: 'Player Efficiency Rating (PER)', en: 'Player Efficiency Rating (PER)' },
    resume: {
      fr: 'Une note par minute qui résume la production de box score, avec ses biais.',
      en: 'A per-minute box-score rating, with a few important blind spots.',
    },
    moyenne: { valeur: per.reperes.moyenne, saison: per.saison },
  },
  {
    page: 'mi-distance',
    rubrique: 'analyses',
    titre: { fr: 'Pourquoi le tir à mi-distance a presque disparu de la NBA', en: 'Why the Midrange Shot Has Nearly Vanished from the NBA' },
    resume: {
      fr: `Les tirs de ${saisons.length} saisons : qui a abandonné la mi-distance, et qui la garde encore en vie.`,
      en: `Every shot from ${saisons.length} seasons: who gave up on the midrange, and who’s still keeping it alive.`,
    },
    date: '2026-12-18',
    couverture: 'mi-distance',
  },
];

// La catégorie affichée sur les cartes.
export const CATEGORIES: Record<Lang, Record<Rubrique, string>> = {
  fr: { jeu: 'Jeux', glossaire: 'Glossaire', analyses: 'Analyse' },
  en: { jeu: 'Games', glossaire: 'Glossary', analyses: 'Analysis' },
};

// Bloc « Continuer » : un jeu, une stat et une analyse, jamais la page ouverte.
// Sans précision ici, on prend la première page de chaque rubrique dans PAGES.
const SUITES: Partial<Record<Page, Page[]>> = {
  'mi-distance': ['jeu', 'efg', 'true-shooting'],
};
export const suite = (page?: Page): EntreePage[] => {
  const rubriqueEntiere = page === 'glossaire' || page === 'analyses' ? page : undefined;
  if (!page || (!rubriqueEntiere && !PAGES.some((p) => p.page === page))) return [];
  const choix = SUITES[page];
  if (choix) return choix.map((c) => PAGES.find((p) => p.page === c)!);
  return (['jeu', 'glossaire', 'analyses'] as const)
    .filter((r) => r !== rubriqueEntiere)
    .flatMap((r) => PAGES.find((p) => p.rubrique === r && p.page !== page) ?? []);
};

// « mi-distance » ne se coupe jamais en fin de ligne. À passer à set:html, pour nos propres textes.
export const sansCoupure = (texte: string) =>
  texte
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/mi-distance/gi, '<span class="insecable">$&</span>');
