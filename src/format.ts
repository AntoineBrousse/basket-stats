// Formats de nombres par langue : « 36,8 % » et « 2 558 » en français, « 36.8% » et « 2,558 » en anglais.
// Utilisé au build et dans le navigateur (calculateur) : ce fichier ne doit rien importer d'autre.

export type Lang = 'en' | 'fr';

const LOCALE: Record<Lang, string> = { en: 'en-US', fr: 'fr-FR' };

export const nombre = (lang: Lang, v: number, decimales = 0) =>
  new Intl.NumberFormat(LOCALE[lang], { minimumFractionDigits: decimales, maximumFractionDigits: decimales }).format(v);

export const pct = (lang: Lang, v: number, decimales = 1) =>
  nombre(lang, v, decimales) + (lang === 'fr' ? ' %' : '%');
