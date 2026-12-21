// Le calcul de l'eFG% et son commentaire, partagés par la page (au build) et le calculateur (dans le navigateur).
import donnees from './data/efg.json';
import { pct, type Lang } from './format';

export const fieldGoalPct = (reussis: number, tentes: number) =>
  tentes > 0 ? (100 * reussis) / tentes : null;

export const effectiveFG = (reussis: number, trois: number, tentes: number) => {
  if (tentes <= 0) return null;
  if (reussis > tentes || trois > reussis) return null;
  return (100 * (reussis + 0.5 * trois)) / tentes;
};

export const affiche = (lang: Lang, reussis: number, trois: number, tentes: number) => {
  const v = effectiveFG(reussis, trois, tentes);
  return v === null ? '–' : pct(lang, v);
};

const VERDICTS = {
  fr: {
    vide: 'Entre au moins un tir tenté.',
    impossible: 'Vérifie tes chiffres : 3 points réussis ≤ tirs réussis ≤ tirs tentés.',
    faible: 'Faible au regard de la NBA actuelle.',
    dessous: 'Sous la moyenne NBA.',
    moyenne: 'Autour ou au-dessus de la moyenne NBA.',
    tres: 'Très efficace (top 25 % de la ligue).',
    elite: 'Élite (top 10 % de la ligue).',
  },
  en: {
    vide: 'Enter at least one FGA.',
    impossible: 'Check your numbers: 3PM ≤ FGM ≤ FGA.',
    faible: 'Poor by today’s NBA standards.',
    dessous: 'Below the NBA average.',
    moyenne: 'Right around or above NBA average.',
    tres: 'Very efficient (top 25% in the league).',
    elite: 'Elite (top 10% in the league).',
  },
};

export const verdict = (lang: Lang, reussis: number, trois: number, tentes: number) => {
  const v = VERDICTS[lang];
  if (tentes <= 0) return v.vide;
  if (reussis > tentes || trois > reussis) return v.impossible;
  const efg = effectiveFG(reussis, trois, tentes)!;
  const r = donnees.reperes;
  if (efg < r.bas) return v.faible;
  if (efg < r.moyenne) return v.dessous;
  if (efg < r.haut) return v.moyenne;
  if (efg < r.elite) return v.tres;
  return v.elite;
};

export interface JoueurProche {
  avant: string;
  joueur: string;
  apres: string;
  joueur_id: number;
}

export const joueurProcheDetail = (lang: Lang, reussis: number, trois: number, tentes: number): JoueurProche | null => {
  const efg = effectiveFG(reussis, trois, tentes);
  if (efg === null) return null;
  const liste = donnees.joueurs_simulateur;
  let proche = liste[0];
  let ecart = Math.abs(efg - proche.efg);
  for (const j of liste) {
    const d = Math.abs(efg - j.efg);
    if (d < ecart) {
      ecart = d;
      proche = j;
    }
  }
  const bas = liste[0];
  const haut = liste[liste.length - 1];
  if (efg < bas.efg - 5) {
    return {
      avant: lang === 'fr' ? 'Sous les repères NBA : ' : 'Below NBA benchmarks: ',
      joueur: bas.joueur,
      apres: lang === 'fr' ? ` (${pct('fr', bas.efg)} en ${donnees.saison})` : ` (${pct('en', bas.efg)} in ${donnees.saison})`,
      joueur_id: bas.joueur_id,
    };
  }
  if (efg > haut.efg + 5) {
    return {
      avant: lang === 'fr' ? 'Au-dessus des finisseurs NBA : ' : 'Above NBA rim finishers: ',
      joueur: haut.joueur,
      apres: lang === 'fr' ? ` (${pct('fr', haut.efg)} en ${donnees.saison})` : ` (${pct('en', haut.efg)} in ${donnees.saison})`,
      joueur_id: haut.joueur_id,
    };
  }
  return {
    avant: lang === 'fr' ? 'Proche de ' : 'Right around ',
    joueur: proche.joueur,
    apres: lang === 'fr' ? ` (${pct('fr', proche.efg)} en ${donnees.saison})` : ` (${pct('en', proche.efg)} in ${donnees.saison})`,
    joueur_id: proche.joueur_id,
  };
};

export const joueurProche = (lang: Lang, reussis: number, trois: number, tentes: number) => {
  const proche = joueurProcheDetail(lang, reussis, trois, tentes);
  return proche ? `${proche.avant}${proche.joueur}${proche.apres}` : '';
};
