import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Nom de domaine du site (vide = adresse github.io déduite du nom du dépôt).
const DOMAINE = 'https://extrapass.app';

// Sinon, l'adresse github.io est déduite toute seule du nom du dépôt.
const [compte, depot] = (process.env.GITHUB_REPOSITORY ?? '').split('/');
const hote = compte ? `${compte.toLowerCase()}.github.io` : 'localhost:4321';
const racine = DOMAINE || !depot || depot.toLowerCase() === hote;

export default defineConfig({
  site: DOMAINE || (compte ? `https://${hote}` : 'http://localhost:4321'),
  base: racine ? '/' : `/${depot}`,
  trailingSlash: 'always',
  integrations: [sitemap({ filter: (page) => !page.includes('mentions-legales') })],
});
