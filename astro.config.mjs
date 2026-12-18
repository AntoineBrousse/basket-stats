import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Quand tu auras un nom de domaine, écris-le ici, ex. 'https://monsite.fr'.
const DOMAINE = '';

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
