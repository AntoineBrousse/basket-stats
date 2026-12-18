// Les réglages du site : tout se change ici.
export const NOM = 'Le basket par les stats'; // nom provisoire
export const GOOGLE = ''; // code de validation Search Console (la valeur de « content »)

// Ajoute une ligne ici pour qu'une page apparaisse dans l'accueil et les rubriques.
export const PAGES = [
  {
    rubrique: 'glossaire',
    url: 'glossaire/true-shooting/',
    titre: 'True Shooting (TS%)',
    resume: 'L’efficacité au tir, lancers francs compris. Avec un calculateur pour mesurer la tienne.',
  },
  {
    rubrique: 'analyses',
    url: 'analyses/tir-mi-distance/',
    titre: 'Le tir à mi-distance a presque disparu de la NBA',
    resume: 'Trente saisons de tirs, deux cartes et l’explication en points par tir.',
  },
];

const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const lien = (chemin = '') => base + chemin;
