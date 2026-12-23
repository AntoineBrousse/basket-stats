// Formats de nombres par langue : « 36,8 % » et « 2 558 » en français, « 36.8% » et « 2,558 » en anglais.
// Utilisé au build et dans le navigateur (calculateur) : ce fichier ne doit rien importer d'autre.

export type Lang = 'en' | 'fr';

const LOCALE: Record<Lang, string> = { en: 'en-US', fr: 'fr-FR' };

export const nombre = (lang: Lang, v: number, decimales = 0) =>
  new Intl.NumberFormat(LOCALE[lang], { minimumFractionDigits: decimales, maximumFractionDigits: decimales }).format(v);

export const pct = (lang: Lang, v: number, decimales = 1) =>
  nombre(lang, v, decimales) + (lang === 'fr' ? ' %' : '%');

// Écart avec son signe : « +11,2 », « −12,6 » (vrai signe moins), « 0,0 ».
export const ecart = (lang: Lang, v: number, decimales = 1) => {
  const texte = nombre(lang, Math.abs(v), decimales);
  return /[1-9]/.test(texte) ? (v > 0 ? '+' : '−') + texte : texte;
};

// Saison : 2012 -> « 2012-13 ».
export const saison = (an: number) => `${an}-${String((an + 1) % 100).padStart(2, '0')}`;

// Date d'une chaîne ISO : « 18 décembre (2026) » en français, « Dec. 18(, 2026) » en anglais (style des médias US).
const MOIS_EN = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'];
export const date = (lang: Lang, iso: string, avecAnnee = false) => {
  const [a, m, j] = iso.split('-').map(Number);
  if (lang === 'en') return `${MOIS_EN[m - 1]} ${j}${avecAnnee ? `, ${a}` : ''}`;
  const mois = new Intl.DateTimeFormat('fr-FR', { month: 'long', timeZone: 'UTC' }).format(new Date(Date.UTC(a, m - 1, j)));
  return `${j} ${mois}${avecAnnee ? ` ${a}` : ''}`;
};
