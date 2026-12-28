// Adresses et dates des pages. Lu par le site (site.ts) et par astro.config.mjs (dates du sitemap) :
// ce fichier ne doit rien importer.

// Chaque page et son adresse dans les deux langues (sans le / du début).
// Les anciennes adresses françaises sont redirigées vers /fr/ dans astro.config.mjs.
export const ROUTES = {
  accueil: { en: '', fr: 'fr/' },
  glossaire: { en: 'glossary/', fr: 'fr/glossaire/' },
  'true-shooting': { en: 'glossary/true-shooting/', fr: 'fr/glossaire/true-shooting/' },
  efg: { en: 'glossary/effective-field-goal/', fr: 'fr/glossaire/efg/' },
  per: { en: 'glossary/player-efficiency-rating/', fr: 'fr/glossaire/per/' },
  'usage-rate': { en: 'glossary/usage-rate/', fr: 'fr/glossaire/usage-rate/' },
  pace: { en: 'glossary/pace/', fr: 'fr/glossaire/pace/' },
  'offensive-rating': { en: 'glossary/offensive-rating/', fr: 'fr/glossaire/offensive-rating/' },
  'defensive-rating': { en: 'glossary/defensive-rating/', fr: 'fr/glossaire/defensive-rating/' },
  'net-rating': { en: 'glossary/net-rating/', fr: 'fr/glossaire/net-rating/' },
  analyses: { en: 'analysis/', fr: 'fr/analyses/' },
  'mi-distance': { en: 'analysis/midrange-shot/', fr: 'fr/analyses/tir-mi-distance/' },
  'depart-0-4': { en: 'analysis/0-4-start-nba/', fr: 'fr/analyses/depart-0-4-nba/' },
  jeu: { en: 'game/', fr: 'fr/jeu/' },
  portrait: { en: 'game/portrait/', fr: 'fr/jeu/portrait/' },
  taille: { en: 'tools/nba-players-by-height/', fr: 'fr/simulateurs/taille-joueur-nba/' },
  anniversaire: { en: 'tools/nba-players-birthday/', fr: 'fr/simulateurs/anniversaire-joueur-nba/' },
  extremes: { en: 'tools/tallest-shortest-nba-players/', fr: 'fr/simulateurs/plus-grand-plus-petit-joueur-nba/' },
  'a-propos': { en: 'about/', fr: 'fr/a-propos/' },
  legal: { en: 'legal/', fr: 'fr/mentions-legales/' },
} as const;
export type Page = keyof typeof ROUTES;

// Date du dernier vrai changement de contenu (texte, chiffres, liens), à mettre à jour avec la page.
// Une retouche de style ne compte pas : Google ignore ces dates dès qu'elles ne sont plus fiables.
export const DATES: Record<Page, { modifie: string; publie?: { en: string; fr: string } }> = {
  accueil: { modifie: '2026-12-24' },
  glossaire: { modifie: '2026-12-24' },
  'true-shooting': { modifie: '2026-12-27' },
  efg: { modifie: '2026-12-24' },
  per: { modifie: '2026-12-24' },
  'usage-rate': { modifie: '2026-12-24' },
  pace: { modifie: '2026-12-24' },
  'offensive-rating': { modifie: '2026-12-24' },
  'defensive-rating': { modifie: '2026-12-24' },
  'net-rating': { modifie: '2026-12-24' },
  analyses: { modifie: '2026-12-23' },
  'mi-distance': { modifie: '2026-12-23', publie: { en: '2026-12-19', fr: '2026-12-18' } },
  'depart-0-4': { modifie: '2026-12-23', publie: { en: '2026-12-23', fr: '2026-12-23' } },
  jeu: { modifie: '2026-12-23' },
  portrait: { modifie: '2026-12-23' },
  taille: { modifie: '2026-12-27' },
  anniversaire: { modifie: '2026-12-28' },
  extremes: { modifie: '2026-12-28' },
  'a-propos': { modifie: '2026-12-28' },
  legal: { modifie: '2026-12-27' },
};
