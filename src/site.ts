// Les réglages du site : tout se change ici.
import type { Lang } from './format';
import depart from './data/depart-0-4.json';
import efg from './data/efg.json';
import per from './data/per.json';
import usg from './data/usg.json';
import pace from './data/pace.json';
import ratings from './data/ratings.json';
import { ROUTES, type Page } from './routes';
import saisons from './data/saisons.json';
import ts from './data/true-shooting.json';
export type { Lang } from './format';
export { ROUTES, DATES, type Page } from './routes'; // adresses et dates des pages

export const NOM = 'Extra Pass';
export const GOOGLE = ''; // code de validation Search Console (la valeur de « content »)
export const LANGUES: Lang[] = ['en', 'fr']; // l'anglais est à la racine, le français sous /fr/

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
    nuit: 'Mode nuit',
    nomLangue: 'Français',
    sousTitre: 'stats NBA expliquées, quiz et jeux du jour',
    source: 'Source des statistiques :',
    independant: 'Site indépendant, sans lien avec la NBA.',
    aPropos: 'À propos',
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
    nuit: 'Dark mode',
    nomLangue: 'English',
    sousTitre: 'NBA stats explained, daily quiz and games',
    source: 'Stats source:',
    independant: 'Independent site, not affiliated with the NBA.',
    aPropos: 'About',
    legal: 'Legal notice',
    continuer: 'Keep going',
    image: 'share.png',
    imageAlt: 'The midrange shot is disappearing: share of NBA shots taken from midrange',
    locale: 'en_US',
  },
};

export type Rubrique = 'jeu' | 'simulateurs' | 'glossaire' | 'analyses';
export interface EntreePage {
  page: Page;
  rubrique: Rubrique;
  titre: Record<Lang, string>;
  resume: Record<Lang, string>;
  moyenne?: { valeur: number; saison: string; pourcentage?: boolean }; // glossaire : la moyenne NBA de la stat
  date?: string; // analyses : la plus récente passe en premier
  couverture?: string; // analyses : public/couvertures/<couverture>-<lang>.png
}

// Ajoute une ligne ici (et la page dans les deux langues) pour qu'elle apparaisse dans l'accueil et les rubriques.
export const PAGES: EntreePage[] = [
  {
    page: 'jeu',
    rubrique: 'jeu',
    titre: { fr: 'Le Profil, le quiz NBA du jour', en: 'The Stat Sheet, the daily NBA quiz' },
    resume: {
      fr: 'Un joueur et une saison cachés, six indices statistiques. Moins tu en ouvres, mieux c’est.',
      en: 'A hidden player and season, six stat clues. The fewer you open, the better.',
    },
  },
  {
    page: 'portrait',
    rubrique: 'jeu',
    titre: { fr: 'Le Portrait, devine le joueur NBA', en: 'The Portrait, guess the NBA player' },
    resume: {
      fr: 'Un joueur NBA caché, une grille d’attributs colorée. Propose des noms et trouve-le.',
      en: 'A hidden NBA player and a colored attribute grid. Guess names and find him.',
    },
  },
  {
    page: 'taille',
    rubrique: 'simulateurs',
    titre: { fr: 'Quel joueur NBA fait ta taille\u00a0?', en: 'Which NBA Players Are Your Height?' },
    resume: {
      fr: 'Entre ta taille et trouve les joueurs qui font la même, depuis 1946.',
      en: 'Enter your height and find every player who matches it, since 1946.',
    },
  },
  {
    page: 'anniversaire',
    rubrique: 'simulateurs',
    titre: { fr: 'Quel joueur NBA est né le même jour que toi\u00a0?', en: 'Which NBA Players Share Your Birthday?' },
    resume: {
      fr: 'Entre ta date de naissance et trouve les joueurs nés le même jour, et ton jumeau NBA.',
      en: 'Enter your birthday and find every player born the same day, plus your NBA twin.',
    },
  },
  {
    page: 'extremes',
    rubrique: 'simulateurs',
    titre: { fr: 'Le plus grand et le plus petit joueur NBA', en: 'The Tallest and Shortest NBA Players' },
    resume: {
      fr: 'Les 10 plus grands et les 10 plus petits de l’histoire, ceux de cette saison, et ta place à côté d’eux.',
      en: 'The 10 tallest and shortest players ever, this season’s extremes, and where you’d stand.',
    },
  },
  {
    page: 'true-shooting',
    rubrique: 'glossaire',
    titre: { fr: 'True Shooting (TS%)', en: 'True Shooting (TS%)' },
    resume: {
      fr: 'Combien de points un joueur marque à chaque tentative, lancers francs compris. Avec un calculateur.',
      en: 'How many points a player scores per try, free throws included. With a calculator.',
    },
    moyenne: { valeur: ts.reperes.moyenne, saison: ts.saison, pourcentage: true },
  },
  {
    page: 'efg',
    rubrique: 'glossaire',
    titre: { fr: 'Effective Field Goal (eFG%)', en: 'Effective Field Goal (eFG%)' },
    resume: {
      fr: 'Le pourcentage au tir où un 3 points compte pour un panier et demi. Avec un calculateur.',
      en: 'Shooting percentage where a made three counts as one and a half makes. With a calculator.',
    },
    moyenne: { valeur: efg.reperes.moyenne, saison: efg.saison, pourcentage: true },
  },
  {
    page: 'per',
    rubrique: 'glossaire',
    titre: { fr: 'Player Efficiency Rating (PER)', en: 'Player Efficiency Rating (PER)' },
    resume: {
      fr: 'Une note par minute\u00a0: ce qu’un joueur réussit, moins ce qu’il gâche.',
      en: 'A per-minute grade: what a player does well, minus what he wastes.',
    },
    moyenne: { valeur: per.reperes.moyenne, saison: per.saison },
  },
  {
    page: 'usage-rate',
    rubrique: 'glossaire',
    titre: { fr: 'Usage Rate (USG%)', en: 'Usage Rate (USG%)' },
    resume: {
      fr: 'La part des attaques de son équipe qu’un joueur termine lui-même, par un tir, des lancers francs ou une perte de balle.',
      en: 'The share of his team’s possessions a player finishes himself, with a shot, free throws or a turnover.',
    },
    moyenne: { valeur: usg.reperes.moyenne, saison: usg.saison, pourcentage: true },
  },
  {
    page: 'pace',
    rubrique: 'glossaire',
    titre: { fr: 'Pace', en: 'Pace' },
    resume: {
      fr: 'Le nombre d’attaques qu’une équipe joue en 48 minutes, la durée d’un match.',
      en: 'The number of possessions a team plays per 48 minutes, the length of a game.',
    },
    moyenne: { valeur: pace.reperes.moyenne, saison: pace.saison },
  },
  {
    page: 'offensive-rating',
    rubrique: 'glossaire',
    titre: { fr: 'Offensive Rating (ORtg)', en: 'Offensive Rating (ORtg)' },
    resume: {
      fr: 'Les points qu’une équipe marque en 100 possessions, qu’elle joue vite ou lentement.',
      en: 'How many points a team scores per 100 possessions, whether it plays fast or slow.',
    },
    moyenne: { valeur: ratings.moyenne, saison: ratings.saison },
  },
  {
    page: 'defensive-rating',
    rubrique: 'glossaire',
    titre: { fr: 'Defensive Rating (DRtg)', en: 'Defensive Rating (DRtg)' },
    resume: {
      fr: 'Les points qu’une équipe encaisse en 100 possessions de l’adversaire. Le plus petit chiffre gagne.',
      en: 'How many points a team allows per 100 opponent possessions. The lowest number wins.',
    },
    moyenne: { valeur: ratings.moyenne, saison: ratings.saison },
  },
  {
    page: 'net-rating',
    rubrique: 'glossaire',
    titre: { fr: 'Net Rating', en: 'Net Rating' },
    resume: {
      fr: 'L’écart entre les points marqués et encaissés, ramené à 100 possessions.',
      en: 'The gap between points scored and points allowed, per 100 possessions.',
    },
    moyenne: { valeur: ratings.net.moyenne, saison: ratings.saison },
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
  {
    page: 'depart-0-4',
    rubrique: 'analyses',
    titre: { fr: 'Commencer la saison à 0-4, c’est foutu\u00a0?', en: 'Is an 0-4 Start a Death Sentence in the NBA?' },
    resume: {
      fr: `${depart.departs} équipes ont perdu leurs quatre premiers matchs. Voici combien sont quand même allées en playoffs.`,
      en: `${depart.departs} teams lost their first four games. Here’s how many still made the playoffs.`,
    },
    date: '2026-12-23',
    couverture: 'depart-0-4',
  },
];

// La catégorie affichée sur les cartes.
export const CATEGORIES: Record<Lang, Record<Rubrique, string>> = {
  fr: { jeu: 'Jeux', simulateurs: 'Simulateur', glossaire: 'Glossaire', analyses: 'Analyse' },
  en: { jeu: 'Games', simulateurs: 'Tool', glossaire: 'Glossary', analyses: 'Analysis' },
};

// Bloc « Continuer » : un jeu, une stat et une analyse, jamais la page ouverte.
// Sans précision ici, on prend la première page de chaque rubrique dans PAGES.
const SUITES: Partial<Record<Page, Page[]>> = {
  'mi-distance': ['jeu', 'efg', 'depart-0-4'],
  'depart-0-4': ['jeu', 'pace', 'mi-distance'],
  portrait: ['jeu', 'taille', 'mi-distance'],
  taille: ['portrait', 'efg', 'mi-distance'],
  anniversaire: ['extremes', 'taille', 'jeu'],
  extremes: ['taille', 'anniversaire', 'jeu'],
  per: ['jeu', 'usage-rate', 'mi-distance'],
  'usage-rate': ['portrait', 'per', 'mi-distance'],
  pace: ['portrait', 'offensive-rating', 'mi-distance'],
  'offensive-rating': ['jeu', 'defensive-rating', 'mi-distance'],
  'defensive-rating': ['portrait', 'net-rating', 'depart-0-4'],
  'net-rating': ['jeu', 'pace', 'depart-0-4'],
  glossaire: ['jeu', 'taille', 'mi-distance'],
  analyses: ['portrait', 'taille', 'true-shooting'],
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
