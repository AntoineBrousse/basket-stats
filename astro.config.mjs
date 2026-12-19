import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Nom de domaine du site (vide = adresse github.io déduite du nom du dépôt).
const DOMAINE = 'https://extrapass.app';

// Sinon, l'adresse github.io est déduite toute seule du nom du dépôt.
const [compte, depot] = (process.env.GITHUB_REPOSITORY ?? '').split('/');
const hote = compte ? `${compte.toLowerCase()}.github.io` : 'localhost:4321';
const racine = DOMAINE || !depot || depot.toLowerCase() === hote;
const base = racine ? '/' : `/${depot}`;

// Anciennes adresses françaises (avant le passage de l'anglais à la racine) -> leur version sous /fr/.
const ANCIENNES = {
  '/glossaire/': '/fr/glossaire/',
  '/glossaire/true-shooting/': '/fr/glossaire/true-shooting/',
  '/analyses/': '/fr/analyses/',
  '/analyses/tir-mi-distance/': '/fr/analyses/tir-mi-distance/',
  '/mentions-legales/': '/fr/mentions-legales/',
};

export default defineConfig({
  site: DOMAINE || (compte ? `https://${hote}` : 'http://localhost:4321'),
  base,
  trailingSlash: 'always',
  redirects: ANCIENNES,
  integrations: [
    sitemap({
      // Toutes les pages des deux langues, sans la 404 ni les anciennes adresses redirigées.
      filter: (page) => {
        const chemin = new URL(page).pathname;
        return !chemin.startsWith('/404') && !(chemin in ANCIENNES);
      },
    }),
  ],
});
