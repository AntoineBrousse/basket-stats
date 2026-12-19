// Le calcul du True Shooting et son commentaire, partagés par la page (au build) et le calculateur (dans le navigateur).
import { pct, type Lang } from './format';

export const trueShooting = (points: number, tirs: number, lancers: number) => {
  const possessions = 2 * (tirs + 0.44 * lancers);
  return possessions ? (100 * points) / possessions : null;
};

export const affiche = (lang: Lang, ts: number | null) => (ts === null ? '–' : pct(lang, ts));

const VERDICTS = {
  fr: {
    vide: 'Entre au moins un tir ou un lancer tenté.',
    impossible: 'Vérifie tes chiffres : il est impossible de dépasser 150 %.',
    faible: 'Faible au regard de la NBA récente.',
    dessous: 'Un peu sous la moyenne NBA récente.',
    moyenne: 'Proche de la moyenne NBA récente.',
    tres: 'Très efficace.',
  },
  en: {
    vide: 'Enter at least one FGA or FTA.',
    impossible: 'Check your numbers: TS% can’t go above 150%.',
    faible: 'Poor by today’s NBA standards.',
    dessous: 'A little below the recent NBA average.',
    moyenne: 'Right around the recent NBA average.',
    tres: 'Very efficient.',
  },
};

export const verdict = (lang: Lang, ts: number | null) => {
  const v = VERDICTS[lang];
  if (ts === null) return v.vide;
  if (ts > 150) return v.impossible;
  if (ts < 50) return v.faible;
  if (ts < 55) return v.dessous;
  if (ts < 60) return v.moyenne;
  return v.tres;
};
