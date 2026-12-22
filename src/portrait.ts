// Le Portrait : logique pure de la grille quotidienne (utilisée dans le navigateur et pour les textes au build).
// Les données viennent de src/data/portrait.json, généré par `python -m nba jeu` depuis la base locale.
import { nombre, type Lang } from './format';
import { faitDraft, pays, poste, taille, tourDraft, type Calendriers, type Draft, type Fiche } from './profil';

// [id, nom, poste, taille_cm, taille_pieds, pays, universite, draft,
//  premiere_saison, derniere_saison, age, maillot, equipes, noms_equipes,
//  [matchs, points, rebonds, passes] en carrière, saison régulière, moyennes par match]
type Moyennes = [number, number, number, number];
export type JoueurPortrait = [
  number, string, string, number, string, string, string, Draft, string, string,
  number, string | null, string[], string[], Moyennes,
];
// Un joueur proposé : une réponse possible ou un autre joueur, dont il peut manquer des données (null).
// Un débutant n'a pas encore de dernière saison : celle en cours ne compte pas.
export type Proposition = [
  number, string, string | null, number | null, string | null, string, string | null, Draft, string, string | null,
  number, string | null, string[], string[], Moyennes?,
];

export interface DonneesPortrait extends Calendriers {
  source: string; // ici, les calendriers donnent l'identifiant d'un joueur
  joueurs: JoueurPortrait[]; // les réponses possibles
  autres: Proposition[]; // ceux qu'on peut seulement proposer
}

export const COLONNES = [
  'poste', 'taille', 'pays', 'universite', 'draft', 'premiere', 'derniere', 'age', 'maillot', 'equipes',
] as const;
export type Colonne = (typeof COLONNES)[number];

type Entete = 'joueur' | Colonne;

export const ENTETES: Record<Lang, Record<Entete, string>> = {
  fr: {
    joueur: 'Joueur',
    poste: 'Poste',
    taille: 'Taille',
    pays: 'Pays',
    universite: 'Université',
    draft: 'Draft',
    premiere: '1re saison',
    derniere: 'Dernière saison',
    age: 'Âge',
    maillot: 'Maillot',
    equipes: 'Équipe(s)',
  },
  en: {
    joueur: 'Player',
    poste: 'Position',
    taille: 'Height',
    pays: 'Country',
    universite: 'College',
    draft: 'Draft',
    premiere: 'First season',
    derniere: 'Last season',
    age: 'Age',
    maillot: 'Number',
    equipes: 'Team(s)',
  },
};

// plus et moins : la valeur est fausse, mais la réponse est au-dessus ou en dessous.
// indisponible : la donnée manque à l'un des deux joueurs.
export type Issue = 'exact' | 'partiel' | 'faux' | 'plus' | 'moins' | 'indisponible';

// Les signes de la grille et de la légende : une seule famille de traits, sur une grille de 16 × 16.
export const TRACES: Record<Issue, string> = {
  exact: 'M3.5 8.5l3 3 6-6.5',
  partiel: 'M2.5 9.2c1.4-2.4 3.2-2.4 5.5-1.2s4.1 1.2 5.5-1.2',
  plus: 'M8 3.5v9M3.5 8h9',
  moins: 'M3.5 8h9',
  faux: 'M4.5 4.5l7 7M11.5 4.5l-7 7',
  indisponible: '',
};

export const DESCRIPTIONS: Record<Lang, Record<Issue, string>> = {
  fr: {
    exact: 'exact', partiel: 'partiel', plus: 'plus haut', moins: 'plus bas', faux: 'faux',
    indisponible: 'non renseigné',
  },
  en: {
    exact: 'exact', partiel: 'partial', plus: 'higher', moins: 'lower', faux: 'wrong',
    indisponible: 'not available',
  },
};

// Le sens d'une valeur ordonnée, avec le mot qui va à sa colonne : la réponse est… que la proposition.
const SENS: Record<Lang, Partial<Record<Colonne, { plus: string; moins: string }>>> = {
  fr: {
    taille: { plus: 'plus grand', moins: 'plus petit' },
    premiere: { plus: 'après', moins: 'avant' },
    derniere: { plus: 'après', moins: 'avant' },
    age: { plus: 'plus âgé', moins: 'plus jeune' },
  },
  en: {
    taille: { plus: 'taller', moins: 'shorter' },
    premiere: { plus: 'later', moins: 'earlier' },
    derniere: { plus: 'later', moins: 'earlier' },
    age: { plus: 'older', moins: 'younger' },
  },
};

const positions = (code: string | null) => code?.split('-') ?? [];
const annee = (saison: string | null) => (saison ? Number(saison.slice(0, 4)) : null);

// Deux ensembles : égalité = exact, recoupement partiel = orange, rien en commun = faux.
export const comparerEnsembles = (cible: Iterable<string>, essai: Iterable<string>): Issue => {
  const a = new Set(cible);
  const b = new Set(essai);
  if (a.size === 0 || b.size === 0) return 'indisponible';
  let communs = 0;
  for (const valeur of a) if (b.has(valeur)) communs += 1;
  if (communs === a.size && a.size === b.size) return 'exact';
  return communs > 0 ? 'partiel' : 'faux';
};

// 'plus' veut dire que la réponse est plus haute que la proposition (pastille +).
export const comparerNombre = (cible: number | null, essai: number | null): Issue =>
  cible === null || essai === null ? 'indisponible' : cible === essai ? 'exact' : cible > essai ? 'plus' : 'moins';

const comparerTexte = (cible: string | null, essai: string | null): Issue =>
  cible === null || essai === null ? 'indisponible' : cible === essai ? 'exact' : 'faux';

export const comparer = (colonne: Colonne, cible: JoueurPortrait, essai: Proposition): Issue => {
  switch (colonne) {
    case 'poste':
      return comparerEnsembles(positions(cible[2]), positions(essai[2]));
    case 'taille':
      return comparerNombre(cible[3], essai[3]);
    case 'pays':
      return comparerTexte(cible[5], essai[5]);
    case 'universite':
      return comparerTexte(cible[6], essai[6]);
    // Le tour, pas l'année : neuf fois sur dix, elle répète celle de la première saison.
    case 'draft':
      return cible[7]?.[1] === essai[7]?.[1] ? 'exact' : 'faux';
    case 'premiere':
      return comparerNombre(annee(cible[8]), annee(essai[8]));
    case 'derniere':
      return comparerNombre(annee(cible[9]), annee(essai[9]));
    case 'age':
      return comparerNombre(cible[10], essai[10]);
    case 'maillot':
      return comparerTexte(cible[11], essai[11]);
    case 'equipes':
      return comparerEnsembles(cible[12], essai[12]);
  }
};

export const valeur = (lang: Lang, joueur: Proposition, colonne: Colonne): string => {
  switch (colonne) {
    case 'poste':
      return joueur[2] ? poste(lang, joueur[2]) : '—';
    case 'taille':
      return joueur[3] && joueur[4] ? taille(lang, joueur[3], joueur[4]) : '—';
    case 'pays':
      return pays(lang, joueur[5]);
    case 'universite':
      return joueur[6] ?? '—';
    case 'draft':
      return tourDraft(lang, joueur[7]);
    case 'premiere':
      return joueur[8];
    case 'derniere':
      return joueur[9] ?? '—';
    case 'age':
      return nombre(lang, joueur[10]);
    case 'maillot':
      return joueur[11] ? `#${joueur[11]}` : '—';
    case 'equipes':
      return joueur[12].length > 0 ? joueur[12].join(' / ') : '—';
  }
};

export interface Case {
  colonne: Colonne;
  valeur: string;
  titre: string; // texte complet au survol (noms des équipes)
  issue: Issue;
  sens: string; // « plus grand », « avant »… ou vide
  description: string;
}

export const cases = (lang: Lang, cible: JoueurPortrait, essai: Proposition): Case[] =>
  COLONNES.map((colonne) => {
    const issue = comparer(colonne, cible, essai);
    return {
      colonne,
      valeur: valeur(lang, essai, colonne),
      titre: colonne === 'equipes' ? essai[13].join(' / ') : '',
      issue,
      sens: issue === 'plus' || issue === 'moins' ? (SENS[lang][colonne]?.[issue] ?? DESCRIPTIONS[lang][issue]) : '',
      description: DESCRIPTIONS[lang][issue],
    };
  });

export const carre = (issue: Issue) =>
  issue === 'exact' ? '🟩' : issue === 'partiel' ? '🟨' : issue === 'indisponible' ? '⬜' : '⬛';

// Grille de partage : une ligne d'émojis par proposition, dans l'ordre des colonnes.
export const grillePartage = (cible: JoueurPortrait, essais: Proposition[]) =>
  essais.map((essai) => COLONNES.map((colonne) => carre(comparer(colonne, cible, essai))).join('')).join('\n');

// L'écran de fin. L'équipe et la dernière saison sont sous le nom : la fiche ne les répète pas.
export const fiche = (lang: Lang, joueur: JoueurPortrait): Fiche => {
  const fr = lang === 'fr';
  const [matchs, points, rebonds, passes] = joueur[14];
  return {
    equipes: joueur[13].join(' / ') || '—',
    saison: fr ? `dernière saison ${joueur[9]}` : `last season ${joueur[9]}`,
    sigles: joueur[12],
    annee: joueur[9],
    decor: joueur[11] ?? '',
    chiffres: [
      { label: fr ? 'matchs en\u00a0carrière' : 'career games', valeur: nombre(lang, matchs) },
      { label: fr ? 'points par\u00a0match' : 'points per\u00a0game', valeur: nombre(lang, points, 1) },
      { label: fr ? 'rebonds par\u00a0match' : 'rebounds per\u00a0game', valeur: nombre(lang, rebonds, 1) },
      { label: fr ? 'passes par\u00a0match' : 'assists per\u00a0game', valeur: nombre(lang, passes, 1) },
    ],
    faits: [
      { label: ENTETES[lang].poste, valeur: poste(lang, joueur[2]) },
      { label: ENTETES[lang].taille, valeur: taille(lang, joueur[3], joueur[4]) },
      { label: ENTETES[lang].pays, valeur: pays(lang, joueur[5]), pays: joueur[5] },
      { label: ENTETES[lang].universite, valeur: joueur[6] },
      { label: ENTETES[lang].maillot, valeur: joueur[11] ? `#${joueur[11]}` : '—' },
      {
        label: fr ? `Âge en ${joueur[9]}` : `Age in ${joueur[9]}`,
        valeur: fr ? `${nombre(lang, joueur[10])} ans` : nombre(lang, joueur[10]),
      },
      { label: ENTETES[lang].premiere, valeur: joueur[8] },
      faitDraft(lang, joueur[7]),
    ],
  };
};

export type FinPortrait = 'gagne' | 'revele';

export const TEXTES = {
  fr: {
    titre: 'Le Portrait',
    chapo:
      'Un joueur caché et une grille d’attributs. Chaque nom proposé colore une ligne : vert quand c’est exact, orange quand c’est partiel, + ou − quand la réponse est au-dessus ou en dessous.',
    commentTitre: 'Comment jouer',
    etapes: [
      'Cherche un joueur par son nom complet et propose-le.',
      'Chaque proposition ajoute une ligne : vert quand c’est exact, orange quand c’est partiel (poste ou équipe en commun), rouge quand c’est faux.',
      'Le + et le − te disent où chercher. «\u00a0+\u00a0plus grand\u00a0» sous la taille : le joueur caché est plus grand que ta proposition.',
      'Tu peux proposer autant de joueurs que tu veux. Tu gagnes en trouvant le joueur caché.',
      'De nouveaux portraits chaque jour à minuit, heure de Paris. Les mêmes pour tout le monde, en français comme en anglais.',
    ],
    note: 'Les attributs viennent de la base NBA locale d’Extra Pass : poste, taille, pays, université, tour de draft, première et dernière saisons du joueur en saison régulière. La saison en cours n’est pas terminée, elle ne compte pas comme dernière saison. L’âge est celui au 1er février de sa dernière saison. Les chiffres de carrière comptent ses saisons régulières terminées.',
    autreJeuTitre: 'Autre jeu',
    autreJeu: 'Le Profil : un joueur et une saison cachés, six indices statistiques',
    liensTitre: 'Pour aller plus loin',
    lienTS: 'Comprendre le True Shooting (TS%)',
    lienMiDistance: 'Pourquoi le tir à mi-distance a presque disparu',
    vide: 'Tape un premier nom pour remplir la grille.',
    legende: [
      { issues: ['exact'], texte: 'Exact.' },
      { issues: ['partiel'], texte: 'En partie juste : un poste ou une équipe en commun.' },
      { issues: ['faux'], texte: 'Faux.' },
      { issues: ['plus', 'moins'], texte: 'La réponse est au-dessus ou en dessous. Le mot à côté dit dans quel sens.' },
      { issues: ['indisponible'], texte: 'Donnée non renseignée.' },
    ],
    placeholders: 'Tape le nom d’un joueur…',
    proposer: 'Proposer',
    essais: (n: number) => `Essais : ${n}`,
    pasDansListe: 'Choisis un joueur dans la liste.',
    dejaPropose: 'Tu as déjà proposé ce joueur.',
    faux: (nom: string) => `Ce n’est pas ${nom}.`,
    gagne: (nom: string) => `C’est ${nom} !`,
    solutionTitre: (nom: string) => `La solution : ${nom}`,
    scoreGagne: (n: number) => `Trouvé en ${n} essai${n > 1 ? 's' : ''}.`,
    scoreRevele: (n: number) =>
      n === 0 ? 'Solution affichée.' : `Solution affichée après ${n} essai${n > 1 ? 's' : ''}.`,
    voirSolution: 'Voir la solution',
    confirmerSolution: 'Vraiment voir la solution ?',
    entrainement: 'Entraînement illimité',
    entrainementTitre: 'Entraînement',
    entrainementSuivant: 'Joueur suivant',
    entrainementInfo: 'Mode entraînement : aucun résultat n’est ajouté aux défis quotidiens.',
    defiDuJour: 'Revenir au défi du jour',
    partager: 'Partager mon résultat',
    copie: 'Copié !',
    autreJeuDuJour: 'Jouer au Profil du jour',
    prochain: (temps: string) => `Prochain portrait dans ${temps}, à minuit heure de Paris.`,
    nouveauDefi: 'Un nouveau portrait est arrivé. Joue-le.',
    resume: (n: number, fin: FinPortrait) =>
      fin === 'gagne'
        ? `trouvé en ${n} essai${n === 1 ? '' : 's'}`
        : `solution affichée${n > 0 ? ` · ${n} essai${n === 1 ? '' : 's'}` : ''}`,
    partage: (numero: number | null, choix: string, grille: string, resume: string, url: string) =>
      [`Extra Pass · ${numero === null ? 'Entraînement — Le Portrait' : `Le Portrait n° ${numero}`} · ${choix}`, grille, resume, url].filter(Boolean).join('\n'),
    ariaListe: 'Suggestions de joueurs',
    ariaEtat: 'Résultat de la proposition',
    ariaGrille: 'Grille des propositions',
    noscript: 'Active JavaScript pour jouer.',
  },
  en: {
    titre: 'The Portrait',
    chapo:
      'A hidden player and a grid of attributes. Every name you guess colors a row: green when exact, orange when partial, + or − when the answer is above or below.',
    commentTitre: 'How to play',
    etapes: [
      'Search for a player by full name and guess.',
      'Each guess adds a row: green when exact, orange when partial (a shared position or team), red when wrong.',
      'The + and − tell you where to look. “+\u00a0taller” under height: the hidden player is taller than your guess.',
      'You can guess as many players as you want. Find the hidden player to win.',
      'New portraits every day at midnight, Paris time. The same for everyone, in English and in French.',
    ],
    note: 'Attributes come from Extra Pass’s local NBA database: position, height, country, college, draft round, and the player’s first and last regular seasons. The current season isn’t over, so it doesn’t count as a last season. Age is as of February 1 of the last season. Career numbers cover completed regular seasons.',
    autreJeuTitre: 'Another game',
    autreJeu: 'The Stat Sheet: a hidden player and season, six stat clues',
    liensTitre: 'Go deeper',
    lienTS: 'Understand True Shooting (TS%)',
    lienMiDistance: 'Why the midrange shot has nearly vanished',
    vide: 'Type a first name to fill the grid.',
    legende: [
      { issues: ['exact'], texte: 'Exact.' },
      { issues: ['partiel'], texte: 'Partly right: a shared position or team.' },
      { issues: ['faux'], texte: 'Wrong.' },
      { issues: ['plus', 'moins'], texte: 'The answer is above or below. The word next to it tells you which way.' },
      { issues: ['indisponible'], texte: 'Data unavailable.' },
    ],
    placeholders: 'Type a player’s name…',
    proposer: 'Guess',
    essais: (n: number) => `Guesses: ${n}`,
    pasDansListe: 'Pick a player from the list.',
    dejaPropose: 'You already guessed that player.',
    faux: (nom: string) => `Not ${nom}.`,
    gagne: (nom: string) => `It’s ${nom}!`,
    solutionTitre: (nom: string) => `The answer: ${nom}`,
    scoreGagne: (n: number) => `Found in ${n} guess${n === 1 ? '' : 'es'}.`,
    scoreRevele: (n: number) =>
      n === 0 ? 'Answer revealed.' : `Answer revealed after ${n} guess${n === 1 ? '' : 'es'}.`,
    voirSolution: 'Show the answer',
    confirmerSolution: 'Really show the answer?',
    entrainement: 'Unlimited practice',
    entrainementTitre: 'Practice',
    entrainementSuivant: 'Next player',
    entrainementInfo: 'Practice mode: results are not added to your daily challenges.',
    defiDuJour: 'Return to today’s challenge',
    partager: 'Share my result',
    copie: 'Copied!',
    autreJeuDuJour: 'Play today’s Stat Sheet',
    prochain: (temps: string) => `Next portrait in ${temps}, at midnight Paris time.`,
    nouveauDefi: 'A new portrait is out. Play it.',
    resume: (n: number, fin: FinPortrait) =>
      fin === 'gagne'
        ? `found in ${n} guess${n === 1 ? '' : 'es'}`
        : `answer revealed${n > 0 ? ` · ${n} guess${n === 1 ? '' : 'es'}` : ''}`,
    partage: (numero: number | null, choix: string, grille: string, resume: string, url: string) =>
      [`Extra Pass · ${numero === null ? 'Practice — The Portrait' : `The Portrait #${numero}`} · ${choix}`, grille, resume, url].filter(Boolean).join('\n'),
    ariaListe: 'Player suggestions',
    ariaEtat: 'Guess result',
    ariaGrille: 'Guess grid',
    noscript: 'Turn on JavaScript to play.',
  },
} as const;

export interface EtatPortrait {
  essais: number[];
  fin: FinPortrait | null;
}

export const lireEtatPortrait = (cle: string): EtatPortrait | null => {
  try {
    const brut = localStorage.getItem(cle);
    if (!brut) return null;
    const etat = JSON.parse(brut) as Partial<EtatPortrait>;
    if (!Array.isArray(etat.essais)) return null;
    return {
      essais: etat.essais.filter((n): n is number => typeof n === 'number'),
      fin: etat.fin === 'gagne' || etat.fin === 'revele' ? etat.fin : null,
    };
  } catch {
    return null;
  }
};

export const ecrireEtatPortrait = (cle: string, etat: EtatPortrait) => {
  try {
    localStorage.setItem(cle, JSON.stringify(etat));
  } catch {
    // mode privé ou stockage plein : le jeu marche quand même
  }
};
