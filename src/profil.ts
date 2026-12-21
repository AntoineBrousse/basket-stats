// Le Profil : logique pure du jeu quotidien (utilisée dans le navigateur, et pour les textes au build).
// Les données viennent de src/data/jeu.json, généré par `python -m nba jeu` depuis la base locale.
import { nombre, pct, type Lang } from './format';

export type Draft = [number, number, number] | null;
// [id, nom, poste, taille_cm, taille_pieds, pays, universite, draft, premiere_saison, carriere]
export type Joueur = [number, string, string, number, string, string, string, Draft, string, string[]];
// [joueur_id, saison, sigles, noms_equipes, matchs, pts, reb, pd, ts, interieur, mi_distance, trois]
export type Profil = [number, string, string, string, number, number, number, number, number, number, number, number];
export interface Donnees {
  source: string;
  date_debut: string;
  joueurs: Joueur[];
  profils: Profil[];
}

export const NB_INDICES = 6;
export const NB_ESSAIS = 8;

export const normaliser = (texte: string) =>
  texte
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[.'’]/g, '')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();

// Date du jour à Paris (AAAA-MM-JJ), pour que tout le monde bascule en même temps.
export const dateParis = (maintenant = new Date()) => {
  const parties = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(maintenant);
  const morceau = (type: string) => parties.find((p) => p.type === type)?.value ?? '';
  return `${morceau('year')}-${morceau('month')}-${morceau('day')}`;
};

// Numéro du jour (1 = date_debut) et index du profil du jour dans la liste.
export const jourDuJeu = (dateDebut: string, total: number, maintenant = new Date()) => {
  const [a1, m1, j1] = dateDebut.split('-').map(Number);
  const [a2, m2, j2] = dateParis(maintenant).split('-').map(Number);
  const ecart = Math.round((Date.UTC(a2, m2 - 1, j2) - Date.UTC(a1, m1 - 1, j1)) / 86400000);
  const jours = Math.max(0, ecart);
  return { numero: jours + 1, index: jours % total };
};

const ordinalFr = (n: number) => (n === 1 ? '1er' : `${n}e`);
const ordinalEn = (n: number) => {
  const r = n % 100;
  if (r >= 11 && r <= 13) return `${n}th`;
  const suffixe = r % 10 === 1 ? 'st' : r % 10 === 2 ? 'nd' : r % 10 === 3 ? 'rd' : 'th';
  return `${n}${suffixe}`;
};

const POSTES: Record<string, Record<Lang, string>> = {
  G: { fr: 'extérieur', en: 'guard' },
  F: { fr: 'ailier', en: 'forward' },
  C: { fr: 'pivot', en: 'center' },
};

export const poste = (lang: Lang, code: string) =>
  code
    .split('-')
    .map((p) => POSTES[p]?.[lang] ?? p)
    .join(' / ');

const PAYS_FR: Record<string, string> = {
  Argentina: 'Argentine',
  Australia: 'Australie',
  Austria: 'Autriche',
  Bahamas: 'Bahamas',
  Belgium: 'Belgique',
  'Bosnia and Herzegovina': 'Bosnie-Herzégovine',
  Brazil: 'Brésil',
  Cameroon: 'Cameroun',
  Canada: 'Canada',
  China: 'Chine',
  Croatia: 'Croatie',
  'Czech Republic': 'République tchèque',
  DRC: 'République démocratique du Congo',
  'Democratic Republic of the Congo': 'République démocratique du Congo',
  'Dominican Republic': 'République dominicaine',
  Finland: 'Finlande',
  France: 'France',
  Georgia: 'Géorgie',
  Germany: 'Allemagne',
  Greece: 'Grèce',
  Haiti: 'Haïti',
  Israel: 'Israël',
  Italy: 'Italie',
  Jamaica: 'Jamaïque',
  Japan: 'Japon',
  Latvia: 'Lettonie',
  Lebanon: 'Liban',
  Lithuania: 'Lituanie',
  Montenegro: 'Monténégro',
  Netherlands: 'Pays-Bas',
  'New Zealand': 'Nouvelle-Zélande',
  Nigeria: 'Nigeria',
  Poland: 'Pologne',
  Portugal: 'Portugal',
  'Puerto Rico': 'Porto Rico',
  Russia: 'Russie',
  Senegal: 'Sénégal',
  Serbia: 'Serbie',
  Slovenia: 'Slovénie',
  Spain: 'Espagne',
  'St. Vincent & Grenadines': 'Saint-Vincent-et-les-Grenadines',
  Sweden: 'Suède',
  Switzerland: 'Suisse',
  Turkey: 'Turquie',
  'US Virgin Islands': 'Îles Vierges des États-Unis',
  USA: 'États-Unis',
  Ukraine: 'Ukraine',
  'United Kingdom': 'Royaume-Uni',
  Venezuela: 'Venezuela',
};

const PAYS_EN: Record<string, string> = {
  USA: 'United States',
  DRC: 'DR Congo',
  'Democratic Republic of the Congo': 'DR Congo',
  'St. Vincent & Grenadines': 'St. Vincent & the Grenadines',
};

export const pays = (lang: Lang, code: string) =>
  lang === 'fr' ? (PAYS_FR[code] ?? code) : (PAYS_EN[code] ?? code);

export const taille = (lang: Lang, cm: number, pieds: string) => {
  if (lang === 'fr') return `${nombre(lang, cm / 100, 2)} m`;
  const [p, po] = pieds.split('-');
  return p && po ? `${p} ft ${po} in` : pieds;
};

export const draft = (lang: Lang, d: Draft) => {
  if (!d) return lang === 'fr' ? 'non drafté' : 'undrafted';
  const [annee, tour, rang] = d;
  if (lang === 'fr') return `drafté en ${annee} (${ordinalFr(tour)} tour, ${ordinalFr(rang)} choix)`;
  return `drafted in ${annee} (${ordinalEn(tour)} round, ${ordinalEn(rang)} pick)`;
};

// Portrait officiel hébergé sur le CDN de NBA.com (même source que PortraitNBA.astro) :
// l'image n'est jamais copiée dans le dépôt, et un joueur ancien peut ne pas en avoir.
export const portrait = (joueurId: number) =>
  `https://cdn.nba.com/headshots/nba/latest/260x190/${joueurId}.png`;

export interface Indice {
  titre: string;
  valeur: string;
}

export interface Fiche {
  equipeSaison: string;
  stats: string;
  tirs: string;
  faits: { label: string; valeur: string }[];
}

// La fiche du joueur, affichée une fois la partie terminée (trouvé, perdu ou solution affichée).
export const fiche = (lang: Lang, joueur: Joueur, profil: Profil): Fiche => {
  const fr = lang === 'fr';
  const [, , posteCode, cm, pieds, paysCode, universite, draftData, debut, carriere] = joueur;
  const [, saisonJouee, , nomsEquipes, matchs, pts, reb, pd, ts, interieur, mi, trois] = profil;
  return {
    equipeSaison: fr ? `${nomsEquipes} · saison ${saisonJouee}` : `${nomsEquipes} · ${saisonJouee} season`,
    stats: `${nombre(lang, pts, 1)} pts · ${nombre(lang, reb, 1)} ${fr ? 'rbds' : 'rebs'} · ${nombre(lang, pd, 1)} ${fr ? 'pds' : 'asts'} · TS ${pct(lang, ts)}`,
    tirs: fr
      ? `Tirs : ${pct(lang, trois, 0)} à 3 points, ${pct(lang, mi, 0)} à mi-distance, ${pct(lang, interieur, 0)} près du panier.`
      : `Shot mix: ${pct(lang, trois, 0)} from three, ${pct(lang, mi, 0)} midrange, ${pct(lang, interieur, 0)} at the rim.`,
    faits: [
      { label: fr ? 'Poste' : 'Position', valeur: poste(lang, posteCode) },
      { label: fr ? 'Taille' : 'Height', valeur: taille(lang, cm, pieds) },
      { label: fr ? 'Pays' : 'Country', valeur: pays(lang, paysCode) },
      { label: fr ? 'Université' : 'College', valeur: universite },
      { label: fr ? 'Draft' : 'Draft', valeur: draft(lang, draftData) },
      { label: fr ? 'Première saison' : 'First season', valeur: debut },
      { label: fr ? 'Matchs joués' : 'Games played', valeur: nombre(lang, matchs) },
      { label: fr ? 'Clubs en carrière' : 'Career teams', valeur: carriere.length > 0 ? carriere.join(', ') : '—' },
    ],
  };
};

export const indice = (lang: Lang, joueur: Joueur, profil: Profil, n: number): Indice => {
  const [, nom, posteCode, cm, pieds, paysCode, universite, draftData, debut, carriere] = joueur;
  const [, saison, , nomsEquipes, matchs, pts, reb, pd, ts, interieur, mi, trois] = profil;

  if (n === 1) {
    return {
      titre: lang === 'fr' ? 'Profil de tir' : 'Shot profile',
      valeur:
        lang === 'fr'
          ? `Répartition de ses tirs : ${pct(lang, trois, 0)} à 3 points, ${pct(lang, mi, 0)} à mi-distance, ${pct(lang, interieur, 0)} près du panier. True Shooting : ${pct(lang, ts)}.`
          : `Shot mix: ${pct(lang, trois, 0)} from three, ${pct(lang, mi, 0)} from midrange, ${pct(lang, interieur, 0)} at the rim. True Shooting: ${pct(lang, ts)}.`,
    };
  }
  if (n === 2) {
    return {
      titre: lang === 'fr' ? 'Production' : 'Production',
      valeur:
        lang === 'fr'
          ? `${nombre(lang, pts, 1)} points, ${nombre(lang, reb, 1)} rebonds, ${nombre(lang, pd, 1)} passes par match (${matchs} matchs).`
          : `${nombre(lang, pts, 1)} points, ${nombre(lang, reb, 1)} rebounds, ${nombre(lang, pd, 1)} assists per game (${matchs} games).`,
    };
  }
  if (n === 3) {
    return {
      titre: lang === 'fr' ? 'Poste et taille' : 'Position and height',
      valeur: `${poste(lang, posteCode)} · ${taille(lang, cm, pieds)}`,
    };
  }
  if (n === 4) {
    return {
      titre: lang === 'fr' ? 'Pays, formation et draft' : 'Country, college and draft',
      valeur: `${pays(lang, paysCode)} · ${universite} · ${draft(lang, draftData)}`,
    };
  }
  if (n === 5) {
    return {
      titre: lang === 'fr' ? 'Équipe et saison' : 'Team and season',
      valeur: lang === 'fr' ? `${nomsEquipes} · saison ${saison}` : `${nomsEquipes} · ${saison} season`,
    };
  }
  const equipes = carriere.length > 0 ? carriere.join(', ') : '—';
  const phraseCarriere =
    lang === 'fr'
      ? carriere.length <= 1
        ? `un seul club : ${equipes}`
        : `clubs en carrière : ${equipes}`
      : carriere.length <= 1
        ? `one team: ${equipes}`
        : `career teams: ${equipes}`;
  return {
    titre: lang === 'fr' ? 'Carrière' : 'Career',
    valeur: (lang === 'fr' ? `Première saison : ${debut} · ` : `First season: ${debut} · `) + phraseCarriere,
  };
};

export const TEXTES = {
  fr: {
    titre: 'Le Profil',
    chapo:
      'Un joueur et une saison cachés. Six indices, du plus statistique au plus évident. Moins tu en ouvres, mieux c’est.',
    commentTitre: 'Comment jouer',
    etapes: [
      'Lis le premier indice, puis cherche un joueur par son nom complet.',
      'Si ce n’est pas lui, ouvre l’indice suivant. Tu peux proposer un joueur à tout moment.',
      'Tu as droit à 6 indices et 8 essais. Ton score est le nombre d’indices ouverts quand tu trouves.',
      'Une fois les 6 indices ouverts, tu peux afficher la solution : la fiche du joueur apparaît et la partie se termine.',
      'Un nouveau profil chaque jour à minuit, heure de Paris. Le même pour tout le monde, en français comme en anglais.',
    ],
    note: 'Les profils viennent de la base NBA locale d’Extra Pass : saison régulière depuis 1997-98, au moins 50 matchs et 25 minutes par match. Les pourcentages de tir sont arrondis.',
    liensTitre: 'Pour aller plus loin',
    lienTS: 'Comprendre le True Shooting (TS%)',
    lienMiDistance: 'Pourquoi le tir à mi-distance a presque disparu',
    charger: 'Chargement du profil…',
    noscript: 'Active JavaScript pour jouer.',
    suivant: (n: number) => `Indice suivant (${n}/${NB_INDICES})`,
    tousOuvets: 'Tous les indices sont ouverts.',
    statsBouton: 'Statistiques',
    statsTitre: 'Statistiques',
    statsFermer: 'Fermer',
    statsGagnees: 'Victoires',
    statsSurParties: (total: number) => `sur ${total} partie${total > 1 ? 's' : ''}`,
    statsSerie: 'Série actuelle',
    statsSerieLegende: 'jours d’affilée',
    statsMeilleureSerie: 'Meilleure série',
    statsIndicesMoyens: 'Indices moyens',
    statsIndicesLegende: 'quand tu trouves',
    statsPremierCoup: 'Du premier coup',
    statsPremierCoupLegende: 'trouvé au 1er essai',
    statsRepartition: 'Victoires par nombre d’indices',
    statsIndice: (n: number) => (n === 1 ? '1 indice' : `${n} indices`),
    statsNonTrouvees: (n: number) => `Parties non trouvées : ${n}`,
    statsVide: 'Aucune partie terminée pour l’instant. Ton premier résultat s’affichera ici.',
    statsNote: 'Tes statistiques restent dans ce navigateur, sans compte.',
    voirSolution: 'Voir la solution',
    autreJeuTitre: 'Autre jeu',
    autreJeu: 'Le Portrait : la grille quotidienne d’attributs',
    solutionTitre: (nom: string) => `La solution : ${nom}`,
    scoreRevele: `Solution affichée après les ${NB_INDICES} indices.`,
    placeholders: 'Tape le nom d’un joueur…',
    proposer: 'Proposer',
    indicesOuverts: (n: number) => `Indices : ${n}/${NB_INDICES}`,
    essaisUtilises: (n: number) => `Essais : ${n}/${NB_ESSAIS}`,
    pasDansListe: 'Choisis un joueur dans la liste.',
    dejaPropose: 'Tu as déjà proposé ce joueur.',
    faux: (nom: string) => `Ce n’est pas ${nom}.`,
    gagne: (nom: string) => `C’est ${nom} !`,
    perdu: (nom: string) => `Perdu ! C’était ${nom}.`,
    scoreGagne: (indices: number, essais: number) =>
      `Trouvé avec ${indices} indice${indices > 1 ? 's' : ''} et ${essais} essai${essais > 1 ? 's' : ''}.`,
    scorePerdu: `Les ${NB_ESSAIS} essais sont épuisés.`,
    reponse: 'Réponse',
    partager: 'Partager mon résultat',
    copie: 'Copié !',
    reviens: 'Nouveau profil demain.',
    resume: (indices: number, essais: number, fin: Fin) =>
      fin === 'gagne'
        ? `${indices}/${NB_INDICES} indices · ${essais} essai${essais === 1 ? '' : 's'}`
        : fin === 'revele'
          ? `solution affichée · ${essais} essai${essais === 1 ? '' : 's'}`
          : `${NB_ESSAIS} essais épuisés`,
    partage: (numero: number, carres: string, resume: string, url: string) =>
      `Extra Pass · Le Profil n° ${numero}\n${carres}\n${resume}\n${url}`,
    ariaListe: 'Suggestions de joueurs',
    ariaEtat: 'Résultat de l’essai',
  },
  en: {
    titre: 'The Stat Sheet',
    chapo:
      'A hidden player and season. Six clues, from most statistical to most obvious. The fewer you open, the better.',
    commentTitre: 'How to play',
    etapes: [
      'Read the first clue, then search for a player by full name.',
      'If it’s not him, open the next clue. You can guess at any time.',
      'You get 6 clues and 8 guesses. Your score is the number of clues open when you find him.',
      'Once all 6 clues are open, you can show the answer: the player’s profile card appears and the game ends.',
      'A new profile every day at midnight, Paris time. The same for everyone, in English and in French.',
    ],
    note: 'Profiles come from Extra Pass’s local NBA database: regular season from 1997-98, at least 50 games and 25 minutes per game. Shot percentages are rounded.',
    liensTitre: 'Go deeper',
    lienTS: 'Understand True Shooting (TS%)',
    lienMiDistance: 'Why the midrange shot has nearly vanished',
    charger: 'Loading today’s profile…',
    noscript: 'Turn on JavaScript to play.',
    suivant: (n: number) => `Next clue (${n}/${NB_INDICES})`,
    tousOuvets: 'All clues are open.',
    statsBouton: 'Stats',
    statsTitre: 'Statistics',
    statsFermer: 'Close',
    statsGagnees: 'Wins',
    statsSurParties: (total: number) => `out of ${total} game${total === 1 ? '' : 's'}`,
    statsSerie: 'Current streak',
    statsSerieLegende: 'days in a row',
    statsMeilleureSerie: 'Best streak',
    statsIndicesMoyens: 'Average clues',
    statsIndicesLegende: 'when you find',
    statsPremierCoup: 'One-shots',
    statsPremierCoupLegende: 'found on the first guess',
    statsRepartition: 'Wins by number of clues',
    statsIndice: (n: number) => (n === 1 ? '1 clue' : `${n} clues`),
    statsNonTrouvees: (n: number) => `Games not found: ${n}`,
    statsVide: 'No finished game yet. Your first result will show up here.',
    statsNote: 'Your stats stay in this browser, with no account.',
    voirSolution: 'Show the answer',
    autreJeuTitre: 'Another game',
    autreJeu: 'The Portrait: the daily attribute grid',
    solutionTitre: (nom: string) => `The answer: ${nom}`,
    scoreRevele: `Answer revealed after all ${NB_INDICES} clues.`,
    placeholders: 'Type a player’s name…',
    proposer: 'Guess',
    indicesOuverts: (n: number) => `Clues: ${n}/${NB_INDICES}`,
    essaisUtilises: (n: number) => `Guesses: ${n}/${NB_ESSAIS}`,
    pasDansListe: 'Pick a player from the list.',
    dejaPropose: 'You already guessed that player.',
    faux: (nom: string) => `Not ${nom}.`,
    gagne: (nom: string) => `It’s ${nom}!`,
    perdu: (nom: string) => `Out of guesses! It was ${nom}.`,
    scoreGagne: (indices: number, essais: number) =>
      `Found with ${indices} clue${indices > 1 ? 's' : ''} and ${essais} guess${essais > 1 ? 'es' : ''}.`,
    scorePerdu: `All ${NB_ESSAIS} guesses used.`,
    reponse: 'Answer',
    partager: 'Share my result',
    copie: 'Copied!',
    reviens: 'New profile tomorrow.',
    resume: (indices: number, essais: number, fin: Fin) =>
      fin === 'gagne'
        ? `${indices}/${NB_INDICES} clues · ${essais} guess${essais === 1 ? '' : 'es'}`
        : fin === 'revele'
          ? `answer revealed · ${essais} guess${essais === 1 ? '' : 'es'}`
          : `${NB_ESSAIS} guesses used`,
    partage: (numero: number, carres: string, resume: string, url: string) =>
      `Extra Pass · The Stat Sheet #${numero}\n${carres}\n${resume}\n${url}`,
    ariaListe: 'Player suggestions',
    ariaEtat: 'Guess result',
  },
} as const;

export type Fin = 'gagne' | 'perdu' | 'revele';

export interface Etat {
  indices: number;
  essais: number[];
  fin: Fin | null;
}

export const carresScore = (indices: number, gagne: boolean) =>
  gagne ? '🟦'.repeat(indices) + '⬜'.repeat(NB_INDICES - indices) : '⬛'.repeat(NB_INDICES);

export const lireEtat = (cle: string): Etat | null => {
  try {
    const brut = localStorage.getItem(cle);
    if (!brut) return null;
    const etat = JSON.parse(brut) as Etat;
    if (typeof etat.indices !== 'number' || !Array.isArray(etat.essais)) return null;
    return {
      indices: Math.min(Math.max(1, etat.indices), NB_INDICES),
      essais: etat.essais.filter((n) => typeof n === 'number'),
      fin: etat.fin === 'gagne' || etat.fin === 'perdu' || etat.fin === 'revele' ? etat.fin : null,
    };
  } catch {
    return null;
  }
};

export const ecrireEtat = (cle: string, etat: Etat) => {
  try {
    localStorage.setItem(cle, JSON.stringify(etat));
  } catch {
    // mode privé ou stockage plein : le jeu marche quand même
  }
};

// --- Statistiques locales (série, victoires, répartition), sans compte ni serveur ---
export interface Stats {
  parties: number;
  gagnees: number;
  serie: number;
  meilleureSerie: number;
  dernierJour: number;
  totalIndices: number;
  totalEssais: number;
  premierCoup: number;
  parIndices: number[]; // 6 entrées : index 0 = victoire avec 1 indice ouvert
}

export const CLE_STATS = 'extrapass:profil:stats';

export const statsVides = (): Stats => ({
  parties: 0,
  gagnees: 0,
  serie: 0,
  meilleureSerie: 0,
  dernierJour: 0,
  totalIndices: 0,
  totalEssais: 0,
  premierCoup: 0,
  parIndices: Array.from({ length: NB_INDICES }, () => 0),
});

export const lireStats = (): Stats => {
  try {
    const brut = localStorage.getItem(CLE_STATS);
    if (!brut) return statsVides();
    const s = JSON.parse(brut) as Partial<Stats>;
    const n = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? Math.floor(v) : 0);
    const parties = n(s.parties);
    const serie = n(s.serie);
    return {
      parties,
      gagnees: Math.min(n(s.gagnees), parties),
      serie,
      meilleureSerie: Math.max(n(s.meilleureSerie), serie),
      dernierJour: n(s.dernierJour),
      totalIndices: n(s.totalIndices),
      totalEssais: n(s.totalEssais),
      premierCoup: n(s.premierCoup),
      parIndices: Array.from({ length: NB_INDICES }, (_, i) => n(s.parIndices?.[i])),
    };
  } catch {
    return statsVides();
  }
};

export const ecrireStats = (stats: Stats) => {
  try {
    localStorage.setItem(CLE_STATS, JSON.stringify(stats));
  } catch {
    // mode privé ou stockage plein : les stats ne sont simplement pas conservées
  }
};

// Une partie terminée ne compte qu'une fois par jour (un rechargement ne recompte pas).
// La série ne continue que si le jour précédent a été gagné ; sinon elle repart à 1 (ou 0 si perdu).
export const enregistrerPartie = (
  stats: Stats,
  numero: number,
  fin: Fin,
  indices: number,
  essais: number,
): Stats => {
  if (stats.dernierJour === numero) return stats;
  const s: Stats = {
    ...stats,
    parIndices: [...stats.parIndices],
    parties: stats.parties + 1,
    dernierJour: numero,
  };
  if (fin === 'gagne') {
    const idx = Math.min(Math.max(1, Math.floor(indices)), NB_INDICES);
    s.gagnees += 1;
    s.totalIndices += idx;
    s.totalEssais += Math.max(1, Math.floor(essais));
    s.parIndices[idx - 1] += 1;
    if (essais === 1) s.premierCoup += 1;
    s.serie = stats.dernierJour === numero - 1 ? stats.serie + 1 : 1;
    s.meilleureSerie = Math.max(stats.meilleureSerie, s.serie);
  } else {
    s.serie = 0;
  }
  return s;
};

// Série encore vivante : si le dernier jour joué est plus vieux qu'hier, elle est retombée à zéro.
export const serieActive = (stats: Stats, numero: number) =>
  stats.dernierJour >= numero - 1 ? stats.serie : 0;

export const indicesMoyens = (stats: Stats) => (stats.gagnees > 0 ? stats.totalIndices / stats.gagnees : 0);
