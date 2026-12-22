// Le calcul de l'eFG% et son commentaire, partagés par la page (au build) et le calculateur (dans le navigateur).
import donnees from './data/efg.json';
import { pct, type Lang } from './format';

export const fieldGoalPct = (reussis: number, tentes: number) => (tentes > 0 ? (100 * reussis) / tentes : null);

const possible = (reussis: number, trois: number, tentes: number) => trois <= reussis && reussis <= tentes;

export const effectiveFG = (reussis: number, trois: number, tentes: number) =>
  tentes > 0 && possible(reussis, trois, tentes) ? (100 * (reussis + 0.5 * trois)) / tentes : null;

export const affiche = (lang: Lang, reussis: number, trois: number, tentes: number) => {
  const v = effectiveFG(reussis, trois, tentes);
  return v === null ? '–' : pct(lang, v);
};

const VERDICTS = {
  fr: {
    vide: 'Entre au moins un tir tenté.',
    impossible: 'Vérifie tes chiffres\u00a0: 3 points réussis ≤ tirs réussis ≤ tirs tentés.',
    bas: 'Dans le quart le moins bon de la ligue.',
    dessous: 'Sous la moyenne NBA.',
    dessus: 'Au-dessus de la moyenne NBA.',
    haut: 'Très bon\u00a0: dans le top 25\u202f% de la ligue.',
    elite: 'Élite\u00a0: dans le top 10\u202f% de la ligue.',
  },
  en: {
    vide: 'Enter at least one FGA.',
    impossible: 'Check your numbers: 3PM ≤ FGM ≤ FGA.',
    bas: 'In the bottom quarter of the league.',
    dessous: 'Below the NBA average.',
    dessus: 'Above the NBA average.',
    haut: 'Very good: top 25% in the league.',
    elite: 'Elite: top 10% in the league.',
  },
};

// Les seuils sont ceux des repères affichés sur la page.
export const verdict = (lang: Lang, reussis: number, trois: number, tentes: number) => {
  const v = VERDICTS[lang];
  const r = donnees.reperes;
  if (!possible(reussis, trois, tentes)) return v.impossible;
  const efg = effectiveFG(reussis, trois, tentes);
  if (efg === null) return v.vide;
  if (efg < r.bas) return v.bas;
  if (efg < r.moyenne) return v.dessous;
  if (efg < r.haut) return v.dessus;
  if (efg < r.elite) return v.haut;
  return v.elite;
};

// Le joueur de la saison de référence dont le chiffre est le plus proche, ou null hors de la plage NBA.
export const joueurProche = (efg: number | null) => {
  const liste = donnees.joueurs_simulateur;
  if (efg === null || efg < liste[0].efg - 0.05 || efg > liste[liste.length - 1].efg + 0.05) return null;
  return liste.reduce((a, b) => (Math.abs(b.efg - efg) < Math.abs(a.efg - efg) ? b : a));
};

export const horsPlage = (lang: Lang, efg: number | null) => {
  if (efg === null) return '';
  const plusBas = efg < donnees.joueurs_simulateur[0].efg;
  if (lang === 'fr') return `${plusBas ? 'Plus bas' : 'Plus haut'} que tous les joueurs à ${donnees.seuil.tirs_tentes} tirs ou plus en ${donnees.saison}.`;
  return `${plusBas ? 'Lower' : 'Higher'} than any player with ${donnees.seuil.tirs_tentes}+ FGA in ${donnees.saison}.`;
};
