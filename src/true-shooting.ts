// Le calcul du True Shooting et son commentaire, partagés par la page (au build) et le calculateur (dans le navigateur).
import donnees from './data/true-shooting.json';
import { pct, type Lang } from './format';

export const tentatives = (tirs: number, lancers: number) => tirs + 0.44 * lancers;

export const trueShooting = (points: number, tirs: number, lancers: number) => {
  const t = tentatives(tirs, lancers);
  return t ? (100 * points) / (2 * t) : null;
};

export const affiche = (lang: Lang, ts: number | null) => (ts === null ? '–' : pct(lang, ts));

const VERDICTS = {
  fr: {
    vide: 'Entre au moins un tir ou un lancer tenté.',
    impossible: 'Vérifie tes chiffres\u00a0: on ne peut pas dépasser 150\u202f%.',
    bas: 'Dans le quart le moins bon de la ligue.',
    dessous: 'Sous la moyenne NBA.',
    dessus: 'Au-dessus de la moyenne NBA.',
    haut: 'Très bon\u00a0: dans le top 25\u202f% de la ligue.',
    elite: 'Élite\u00a0: dans le top 10\u202f% de la ligue.',
  },
  en: {
    vide: 'Enter at least one FGA or FTA.',
    impossible: 'Check your numbers: TS% can’t go above 150%.',
    bas: 'In the bottom quarter of the league.',
    dessous: 'Below the NBA average.',
    dessus: 'Above the NBA average.',
    haut: 'Very good: top 25% in the league.',
    elite: 'Elite: top 10% in the league.',
  },
};

export const verdict = (lang: Lang, ts: number | null) => {
  const v = VERDICTS[lang];
  const r = donnees.reperes;
  if (ts === null) return v.vide;
  if (ts > 150) return v.impossible;
  if (ts < r.bas) return v.bas;
  if (ts < r.moyenne) return v.dessous;
  if (ts < r.haut) return v.dessus;
  if (ts < r.elite) return v.haut;
  return v.elite;
};

// Le joueur de la saison de référence dont le chiffre est le plus proche, ou null hors de la plage NBA.
export const joueurProche = (ts: number | null) => {
  const liste = donnees.joueurs_simulateur;
  if (ts === null || ts < liste[0].ts - 0.05 || ts > liste[liste.length - 1].ts + 0.05) return null;
  return liste.reduce((a, b) => (Math.abs(b.ts - ts) < Math.abs(a.ts - ts) ? b : a));
};

export const horsPlage = (lang: Lang, ts: number | null) => {
  if (ts === null || ts > 150) return '';
  const plusBas = ts < donnees.joueurs_simulateur[0].ts;
  if (lang === 'fr') return `${plusBas ? 'Plus bas' : 'Plus haut'} que tous les joueurs à ${donnees.seuil.tirs_tentes} tirs ou plus en ${donnees.saison}.`;
  return `${plusBas ? 'Lower' : 'Higher'} than any player with ${donnees.seuil.tirs_tentes}+ FGA in ${donnees.saison}.`;
};
