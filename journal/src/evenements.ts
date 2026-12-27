/**
 * Pages vues, parties jouées et usage des simulateurs, envoyés par le navigateur (src/mesure.ts).
 *
 * L'adresse est publique, n'importe qui peut y écrire : seules les valeurs
 * prévues passent, tout le reste est refusé. Aucune donnée libre n'est gardée.
 */

export const CHEMIN_EVENEMENT = '/evenement';
const TAILLE_MAX = 1000;

export interface Evenement {
  type: 'page' | 'debut' | 'fin' | 'outil';
  langue: 'fr' | 'en';
  chemin: string | null;
  referent_hote: string | null;
  jeu: string | null;
  mode: string | null;
  groupe: string | null;
  niveau: string | null;
  resultat: string | null;
  essais: number | null;
}

const parmi = (valeur: unknown, permises: readonly string[]): string | null =>
  typeof valeur === 'string' && permises.includes(valeur) ? valeur : null;

const RIEN = { chemin: null, referent_hote: null, jeu: null, mode: null, groupe: null, niveau: null, resultat: null, essais: null };

/** Renvoie l'événement à enregistrer, ou null si le message n'est pas exactement ce que le site envoie. */
export function lireEvenement(corps: string, hote: string): Evenement | null {
  if (corps.length > TAILLE_MAX) return null;
  let m: Record<string, unknown>;
  try {
    m = JSON.parse(corps);
  } catch {
    return null;
  }
  if (!m || typeof m !== 'object') return null;

  if (m.type === 'page') {
    if (typeof m.chemin !== 'string' || !/^\/(?:[a-z0-9-]+\/)*$/.test(m.chemin) || m.chemin.length > 128) return null;
    const referent = typeof m.referent === 'string' ? m.referent.toLowerCase().replace(/^www\./, '') : '';
    if (typeof m.arrivee !== 'boolean') return null;
    const externe = referent !== hote.replace(/^www\./, '') && /^[a-z0-9.-]{3,120}$/.test(referent);
    return {
      ...RIEN,
      type: 'page',
      langue: m.chemin.startsWith('/fr/') ? 'fr' : 'en',
      chemin: m.chemin,
      referent_hote: m.arrivee ? (externe ? referent : '(direct)') : null,
    };
  }

  // Simulateur : la première fois qu'une action a lieu sur la page, sans la valeur entrée.
  if (m.type === 'outil') {
    const langue = parmi(m.langue, ['fr', 'en']);
    const outil = parmi(m.outil, ['anniversaire', 'taille']);
    const action = parmi(m.action, ['date', 'joueur', 'annee', 'partage', 'lien', 'taille']);
    if (!langue || !outil || !action) return null;
    return { ...RIEN, type: 'outil', langue: langue as 'fr' | 'en', jeu: outil, mode: action };
  }

  if (m.type !== 'debut' && m.type !== 'fin') return null;
  const langue = parmi(m.langue, ['fr', 'en']);
  const jeu = parmi(m.jeu, ['profil', 'portrait']);
  const mode = parmi(m.mode, ['quotidien', 'entrainement']);
  const groupe = parmi(m.groupe, ['tous', 'actifs', 'anciens']);
  const niveau = parmi(m.niveau, ['rookie', 'confirme', 'veteran']);
  if (!langue || !jeu || !mode || !groupe || !niveau) return null;
  const partie = { ...RIEN, langue: langue as 'fr' | 'en', jeu, mode, groupe, niveau };
  if (m.type === 'debut') return { ...partie, type: 'debut' };

  const resultat = parmi(m.resultat, jeu === 'profil' ? ['gagne', 'perdu'] : ['gagne', 'revele']);
  const essais = m.essais;
  if (!resultat || typeof essais !== 'number' || !Number.isInteger(essais) || essais < 0 || essais > 999) return null;
  return { ...partie, type: 'fin', resultat, essais };
}
