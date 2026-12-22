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
  analyses: { en: 'analysis/', fr: 'fr/analyses/' },
  'mi-distance': { en: 'analysis/midrange-shot/', fr: 'fr/analyses/tir-mi-distance/' },
  jeu: { en: 'game/', fr: 'fr/jeu/' },
  portrait: { en: 'game/portrait/', fr: 'fr/jeu/portrait/' },
  taille: { en: 'tools/nba-players-by-height/', fr: 'fr/simulateurs/taille-joueur-nba/' },
  'a-propos': { en: 'about/', fr: 'fr/a-propos/' },
  legal: { en: 'legal/', fr: 'fr/mentions-legales/' },
} as const;
export type Page = keyof typeof ROUTES;

// Date du dernier vrai changement de contenu (texte, chiffres, liens), à mettre à jour avec la page.
// Une retouche de style ne compte pas : Google ignore ces dates dès qu'elles ne sont plus fiables.
export const DATES: Record<Page, { modifie: string; publie?: { en: string; fr: string } }> = {
  accueil: { modifie: '2026-12-22' },
  glossaire: { modifie: '2026-12-22' },
  'true-shooting': { modifie: '2026-12-22' },
  efg: { modifie: '2026-12-22' },
  per: { modifie: '2026-12-22' },
  analyses: { modifie: '2026-12-22' },
  'mi-distance': { modifie: '2026-12-22', publie: { en: '2026-12-19', fr: '2026-12-18' } },
  jeu: { modifie: '2026-12-22' },
  portrait: { modifie: '2026-12-22' },
  taille: { modifie: '2026-12-22' },
  'a-propos': { modifie: '2026-12-22' },
  legal: { modifie: '2026-12-22' },
};
