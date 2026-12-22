// Le Profil : logique pure du jeu quotidien (utilisée dans le navigateur, et pour les textes au build).
// Les données viennent de src/data/jeu.json, généré par `python -m nba jeu` depuis la base locale.
import { nombre, pct, type Lang } from './format';

export type Draft = [number, number, number] | null;
// [id, nom, poste, taille_cm, taille_pieds, pays, universite, draft, premiere_saison, carriere]
export type Joueur = [number, string, string, number, string, string, string, Draft, string, string[]];
// [joueur_id, saison, sigles, noms_equipes, matchs, pts, reb, pd, ts, interieur, mi_distance, trois]
export type Profil = [number, string, string, string, number, number, number, number, number, number, number, number];
// Les deux choix du joueur, communs aux deux jeux : quel groupe chercher, et à quel niveau.
export const GROUPES = ['tous', 'actifs', 'anciens'] as const;
export type Groupe = (typeof GROUPES)[number];
export const NIVEAUX = ['rookie', 'confirme', 'veteran'] as const; // du plus connu au moins connu
export type Niveau = (typeof NIVEAUX)[number];
export interface Choix {
  groupe: Groupe;
  niveau: Niveau;
}
export const CHOIX_DEFAUT: Choix = { groupe: 'tous', niveau: 'rookie' };

// Un joueur absent des deux groupes (blessé, sans club…) n'est la réponse que dans « tous ».
// Un joueur absent des deux niveaux listés est au niveau vétéran.
export interface Calendriers {
  date_debut: string;
  actifs: number[]; // identifiants des joueurs
  anciens: number[];
  niveaux: { rookie: number[]; confirme: number[] };
  programmes: Record<Groupe, Record<Niveau, number[]>>; // réponse de chaque jour, à partir de date_debut
}
export interface Donnees extends Calendriers {
  source: string; // ici, les calendriers donnent l'index d'un profil
  joueurs: Joueur[]; // les réponses possibles
  autres: [number, string, string][]; // ceux qu'on peut seulement proposer : id, nom, premiere_saison
  profils: Profil[];
}

export const TEXTES_CHOIX = {
  fr: {
    groupe: 'Joueurs',
    groupes: { tous: 'Tous', actifs: 'En activité', anciens: 'Anciens' },
    niveau: 'Niveau',
    niveaux: { rookie: 'Rookie', confirme: 'Confirmé', veteran: 'Vétéran' },
    partage: { tous: '', actifs: 'Joueurs en activité', anciens: 'Anciens joueurs' },
    etapes: [
      'Choisis tes joueurs : tous, en activité ou anciens.',
      'Choisis ton niveau. Rookie : les stars. Confirmé : des joueurs connus. Vétéran : les moins connus. Chaque combinaison a son défi du jour.',
      'Tu peux proposer tous les joueurs vus en NBA depuis 1997-98. La réponse, elle, a toujours fait au moins une saison à 50 matchs et 25 minutes de moyenne.',
    ],
    note: '« En activité » : les joueurs déjà vus en NBA cette saison. « Anciens » : ceux qui n’ont joué ni cette saison, ni la précédente. Le niveau dépend des statistiques en carrière, complétées par une liste tenue à la main.',
  },
  en: {
    groupe: 'Players',
    groupes: { tous: 'All', actifs: 'Active', anciens: 'Former' },
    niveau: 'Level',
    niveaux: { rookie: 'Rookie', confirme: 'Pro', veteran: 'Veteran' },
    partage: { tous: '', actifs: 'Active players', anciens: 'Former players' },
    etapes: [
      'Choose your players: all, active or former.',
      'Choose your level. Rookie: the stars. Pro: well-known players. Veteran: the least known. Every combination has its own daily challenge.',
      'You can guess anyone who has played in the NBA since 1997-98. The answer always has at least one season with 50 games and 25 minutes per game.',
    ],
    note: '“Active” means players who have appeared in the NBA this season. “Former” means those who played neither this season nor the last one. Levels are based on career stats, plus a hand-kept list.',
  },
} as const;

// « Joueurs en activité · Vétéran » : dans le résultat partagé et le titre des statistiques.
export const nomChoix = (lang: Lang, { groupe, niveau }: Choix) => {
  const t = TEXTES_CHOIX[lang];
  return [t.partage[groupe], t.niveaux[niveau]].filter(Boolean).join(' · ');
};

export const calendrier = (donnees: Calendriers, { groupe, niveau }: Choix) => donnees.programmes[groupe][niveau];

// Tirage de l'entraînement : ce joueur peut-il être la réponse ?
export const selonChoix = (donnees: Calendriers, { groupe, niveau }: Choix) => {
  const membres = groupe === 'tous' ? null : new Set(donnees[groupe]);
  const rookie = new Set(donnees.niveaux.rookie);
  const confirme = new Set(donnees.niveaux.confirme);
  const niveauDe = (id: number): Niveau => (rookie.has(id) ? 'rookie' : confirme.has(id) ? 'confirme' : 'veteran');
  return (id: number) => (!membres || membres.has(id)) && niveauDe(id) === niveau;
};

// Recherche : on n'écarte que l'autre groupe, pour qu'un joueur blessé reste proposable partout.
// Le niveau n'y change rien : la liste ne doit pas dire qui est une star.
export const proposables = <T extends { id: number }>(donnees: Calendriers, { groupe }: Choix, joueurs: T[]) => {
  if (groupe === 'tous') return joueurs;
  const ecartes = new Set(donnees[groupe === 'actifs' ? 'anciens' : 'actifs']);
  return joueurs.filter((j) => !ecartes.has(j.id));
};

const estDefaut = (c: Choix) => c.groupe === CHOIX_DEFAUT.groupe && c.niveau === CHOIX_DEFAUT.niveau;

// Le choix par défaut garde les clés d'avant les choix : les parties et les séries en cours ne sont pas perdues.
export const cleChoix = (jeu: 'profil' | 'portrait', choix: Choix, suite: string | number) =>
  `extrapass:${jeu}:${estDefaut(choix) ? '' : `${choix.groupe}-${choix.niveau}:`}${suite}`;

// Ancre du lien partagé, comme #actifs-veteran.
export const ancreChoix = (choix: Choix) => (estDefaut(choix) ? '' : `#${choix.groupe}-${choix.niveau}`);

// Le choix est retenu et partagé par les deux jeux. Celui d'un lien partagé passe avant.
const CLE_CHOIX = 'extrapass:choix';
const lireChoix = (): Choix => {
  const lire = (texte: string | null): Choix | null => {
    const [g, n] = (texte ?? '').split('-');
    const groupe = GROUPES.find((x) => x === g);
    const niveau = NIVEAUX.find((x) => x === n);
    return groupe && niveau ? { groupe, niveau } : null;
  };
  const ancre = lire(location.hash.slice(1));
  if (ancre) return ancre;
  try {
    return lire(localStorage.getItem(CLE_CHOIX)) ?? CHOIX_DEFAUT;
  } catch {
    return CHOIX_DEFAUT;
  }
};

// Coche les bons boutons, prévient à chaque changement et renvoie le choix de départ.
export const brancherChoix = (racine: HTMLElement, changer: (choix: Choix) => void): Choix => {
  const depart = lireChoix();
  const choix = { ...depart };
  for (const bouton of racine.querySelectorAll<HTMLInputElement>('.choix input')) {
    bouton.checked = bouton.value === choix.groupe || bouton.value === choix.niveau;
    bouton.addEventListener('change', () => {
      if (bouton.name === 'groupe') choix.groupe = bouton.value as Groupe;
      else choix.niveau = bouton.value as Niveau;
      try {
        localStorage.setItem(CLE_CHOIX, `${choix.groupe}-${choix.niveau}`);
      } catch {
        // mode privé ou stockage plein : le choix vaut pour cette visite
      }
      if (location.hash) history.replaceState(null, '', location.pathname + location.search);
      changer({ ...choix });
    });
  }
  return depart;
};

export const NB_INDICES = 6; // et autant d'essais : une erreur ouvre l'indice suivant

export const normaliser = (texte: string) =>
  texte
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[.'’]/g, '')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();

// Joueurs à suggérer pour une saisie : ceux dont c'est le nom de famille, puis les débuts de mot, puis le reste.
// Toujours par ordre alphabétique : l'ordre des données ne doit jamais trahir le calendrier.
// Quatre-vingts au plus : « williams » en donne déjà 61.
export const suggerer = <T extends { cle: string }>(joueurs: T[], saisie: string, max = 80): T[] => {
  const q = normaliser(saisie);
  if (!q) return [];
  const rang = (cle: string) => {
    const famille = cle.replace(/ (jr|sr|ii|iii|iv)$/, '').replace(/^\S+ /, '');
    if (famille === q) return 0;
    if (` ${cle}`.includes(` ${q}`)) return 1;
    return cle.includes(q) ? 2 : 3;
  };
  return joueurs
    .map((joueur) => ({ joueur, rang: rang(joueur.cle) }))
    .filter((r) => r.rang < 3)
    .sort((a, b) => a.rang - b.rang || a.joueur.cle.localeCompare(b.joueur.cle))
    .slice(0, max)
    .map((r) => r.joueur);
};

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

// Numéro du jour (1 = date_debut) et index dans le calendrier, qui repart du début une fois fini.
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
  Angola: 'Angola',
  'Antigua and Barbuda': 'Antigua-et-Barbuda',
  Argentina: 'Argentine',
  Australia: 'Australie',
  Austria: 'Autriche',
  Bahamas: 'Bahamas',
  Belgium: 'Belgique',
  Belize: 'Belize',
  'Bosnia and Herzegovina': 'Bosnie-Herzégovine',
  Brazil: 'Brésil',
  'British Virgin Islands': 'Îles Vierges britanniques',
  Bulgaria: 'Bulgarie',
  'Cabo Verde': 'Cap-Vert',
  Cameroon: 'Cameroun',
  Canada: 'Canada',
  Congo: 'République du Congo',
  China: 'Chine',
  Colombia: 'Colombie',
  Croatia: 'Croatie',
  Cuba: 'Cuba',
  'Czech Republic': 'République tchèque',
  DRC: 'République démocratique du Congo',
  Denmark: 'Danemark',
  'Dominican Republic': 'République dominicaine',
  Egypt: 'Égypte',
  Estonia: 'Estonie',
  Finland: 'Finlande',
  France: 'France',
  Gabon: 'Gabon',
  Georgia: 'Géorgie',
  Germany: 'Allemagne',
  Ghana: 'Ghana',
  Greece: 'Grèce',
  Guinea: 'Guinée',
  Haiti: 'Haïti',
  Iran: 'Iran',
  Ireland: 'Irlande',
  Israel: 'Israël',
  Italy: 'Italie',
  Jamaica: 'Jamaïque',
  Japan: 'Japon',
  Latvia: 'Lettonie',
  Lebanon: 'Liban',
  Lithuania: 'Lituanie',
  Macedonia: 'Macédoine du Nord',
  Mali: 'Mali',
  Mexico: 'Mexique',
  Montenegro: 'Monténégro',
  Netherlands: 'Pays-Bas',
  'New Zealand': 'Nouvelle-Zélande',
  Nicaragua: 'Nicaragua',
  Nigeria: 'Nigeria',
  Panama: 'Panama',
  Poland: 'Pologne',
  Portugal: 'Portugal',
  'Puerto Rico': 'Porto Rico',
  Romania: 'Roumanie',
  Russia: 'Russie',
  'Saint Lucia': 'Sainte-Lucie',
  Scotland: 'Écosse',
  Senegal: 'Sénégal',
  Serbia: 'Serbie',
  Slovenia: 'Slovénie',
  'South Korea': 'Corée du Sud',
  'South Sudan': 'Soudan du Sud',
  Spain: 'Espagne',
  'St. Vincent & Grenadines': 'Saint-Vincent-et-les-Grenadines',
  Sudan: 'Soudan',
  Sweden: 'Suède',
  Switzerland: 'Suisse',
  Tanzania: 'Tanzanie',
  'Trinidad and Tobago': 'Trinité-et-Tobago',
  Tunisia: 'Tunisie',
  Turkey: 'Turquie',
  'US Virgin Islands': 'Îles Vierges des États-Unis',
  USA: 'États-Unis',
  Ukraine: 'Ukraine',
  'United Kingdom': 'Royaume-Uni',
  Uruguay: 'Uruguay',
  Venezuela: 'Venezuela',
};

const PAYS_EN: Record<string, string> = {
  USA: 'United States',
  DRC: 'DR Congo',
  Congo: 'Republic of the Congo',
  Macedonia: 'North Macedonia',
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

// « 1er tour », « 2e tour » ou « non drafté » : la colonne Draft du Portrait.
export const tourDraft = (lang: Lang, d: Draft) => {
  if (!d) return draft(lang, d);
  return lang === 'fr' ? `${ordinalFr(d[1])} tour` : `${ordinalEn(d[1])} round`;
};

// Portrait officiel hébergé sur le CDN de NBA.com (même source que PortraitNBA.astro) :
// l'image n'est jamais copiée dans le dépôt, et un joueur ancien peut ne pas en avoir.
export const portrait = (joueurId: number) =>
  `https://cdn.nba.com/headshots/nba/latest/260x190/${joueurId}.png`;

// Identifiants NBA utilisés par les logos officiels du CDN, qui ne donne que le logo d'aujourd'hui.
// Les équipes qui ont changé de nom (Seattle, Vancouver, New Jersey…) n'en ont donc pas ici.
const LOGOS_EQUIPE: Record<string, number> = {
  ATL: 1610612737,
  BOS: 1610612738,
  BKN: 1610612751,
  BRK: 1610612751,
  CHA: 1610612766,
  CHH: 1610612766,
  CHI: 1610612741,
  CHO: 1610612766,
  CLE: 1610612739,
  DAL: 1610612742,
  DEN: 1610612743,
  DET: 1610612765,
  GSW: 1610612744,
  GOS: 1610612744,
  HOU: 1610612745,
  IND: 1610612754,
  LAC: 1610612746,
  LAL: 1610612747,
  MEM: 1610612763,
  MIA: 1610612748,
  MIL: 1610612749,
  MIN: 1610612750,
  NOP: 1610612740,
  NYK: 1610612752,
  OKC: 1610612760,
  ORL: 1610612753,
  PHI: 1610612755,
  PHL: 1610612755,
  PHX: 1610612756,
  PHO: 1610612756,
  POR: 1610612757,
  SAC: 1610612758,
  SAS: 1610612759,
  SAN: 1610612759,
  SFO: 1610612744,
  TOR: 1610612761,
  UTA: 1610612762,
  UTH: 1610612762,
  WAS: 1610612764,
};

// NBA.com fournit chaque logo pour fond clair (L) et pour fond sombre (D) : on suit le mode jour ou nuit de la page.
const adresseLogo = (id: string, sombre = document.documentElement.dataset.theme === 'dark') =>
  `https://cdn.nba.com/logos/nba/${id}/primary/${sombre ? 'D' : 'L'}/logo.svg`;
let suiviTheme: MutationObserver | undefined;

// fondSombre : le bloc reste sombre même de jour, comme l'écran de fin.
export const ajouterLogos = (conteneur: HTMLElement, sigles: string[], saison = '', fondSombre = false) => {
  if (!suiviTheme) {
    suiviTheme = new MutationObserver(() =>
      document.querySelectorAll<HTMLImageElement>('.logo-equipe[data-equipe]').forEach((l) => { l.src = adresseLogo(l.dataset.equipe!); }));
    suiviTheme.observe(document.documentElement, { attributeFilter: ['data-theme'] });
  }
  const bloc = document.createElement('span');
  bloc.className = 'logos-equipes';
  for (const sigle of new Set(sigles)) {
    const id = LOGOS_EQUIPE[sigle];
    if (!id || (sigle === 'CHA' && saison && saison < '2014-15')) continue; // CHA : les Bobcats jusqu'en 2014
    const logo = document.createElement('img');
    logo.className = 'logo-equipe';
    logo.width = 50;
    logo.height = 50;
    logo.loading = 'lazy';
    logo.alt = sigle;
    logo.title = sigle;
    if (fondSombre) logo.src = adresseLogo(String(id), true);
    else {
      logo.dataset.equipe = String(id); // à changer avec le mode
      logo.src = adresseLogo(String(id));
    }
    logo.addEventListener('error', () => logo.remove());
    bloc.append(logo);
  }
  if (bloc.childElementCount > 0) conteneur.append(bloc);
};

export interface Indice {
  titre: string;
  valeur: string;
}

// Ce que montre l'écran de fin des deux jeux (EcranFin.astro).
export type Fait = { label: string; valeur: string; pays?: string }; // pays : le nom de NBA.com, pour le drapeau
export interface Fiche {
  equipes: string;
  saison: string; // « saison 2005-06 », après le nom de l'équipe
  sigles: string[];
  annee: string; // choisit les logos : ceux de l'époque
  decor: string; // en grand derrière le joueur
  chiffres: Fait[];
  tirs?: (Fait & { part: number })[];
  faits: Fait[];
}

// « Draft 2001 » et « 1er tour, 26e choix », ou « Draft » et « non drafté ».
export const faitDraft = (lang: Lang, d: Draft): Fait => {
  if (!d) return { label: 'Draft', valeur: draft(lang, d) };
  return lang === 'fr'
    ? { label: `Draft ${d[0]}`, valeur: `${tourDraft(lang, d)}, ${ordinalFr(d[2])} choix` }
    : { label: `${d[0]} draft`, valeur: `${tourDraft(lang, d)}, ${ordinalEn(d[2])} pick` };
};

// L'écran de fin du Profil : les stats de la saison cachée, puis le joueur.
// Le décor est le sigle de l'équipe : la base n'a qu'un numéro de maillot par joueur, pas un par saison.
export const fiche = (lang: Lang, joueur: Joueur, profil: Profil): Fiche => {
  const fr = lang === 'fr';
  const [, , posteCode, cm, pieds, paysCode, universite, draftData, debut, carriere] = joueur;
  const [, annee, sigles, equipes, matchs, pts, reb, pd, ts, interieur, mi, trois] = profil;
  const part = (n: number, label: string) => ({ label, valeur: pct(lang, n, 0), part: n });
  return {
    equipes,
    saison: fr ? `saison ${annee}` : `${annee} season`,
    sigles: sigles.split('/'),
    annee,
    decor: sigles.replaceAll('/', ' '),
    chiffres: [
      { label: fr ? 'points par\u00a0match' : 'points per\u00a0game', valeur: nombre(lang, pts, 1) },
      { label: fr ? 'rebonds par\u00a0match' : 'rebounds per\u00a0game', valeur: nombre(lang, reb, 1) },
      { label: fr ? 'passes par\u00a0match' : 'assists per\u00a0game', valeur: nombre(lang, pd, 1) },
      { label: 'True Shooting\u00a0%', valeur: nombre(lang, ts, 1) },
    ],
    tirs: [
      part(trois, fr ? 'à 3\u00a0points' : 'from three'),
      part(mi, fr ? 'à mi-distance' : 'midrange'),
      part(interieur, fr ? 'près du panier' : 'at the rim'),
    ],
    faits: [
      { label: fr ? 'Poste' : 'Position', valeur: poste(lang, posteCode) },
      { label: fr ? 'Taille' : 'Height', valeur: taille(lang, cm, pieds) },
      { label: fr ? 'Pays' : 'Country', valeur: pays(lang, paysCode), pays: paysCode },
      { label: fr ? 'Université' : 'College', valeur: universite },
      { label: fr ? `Matchs en ${annee}` : `Games in ${annee}`, valeur: nombre(lang, matchs) },
      { label: fr ? '1re saison' : 'First season', valeur: debut },
      faitDraft(lang, draftData),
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
      'Un joueur et une saison cachés, six essais. Chaque erreur ouvre un nouvel indice, du plus statistique au plus évident.',
    commentTitre: 'Comment jouer',
    etapes: [
      'Lis le premier indice, puis propose un joueur.',
      'Raté ? L’indice suivant s’ouvre. Pas d’idée ? Passe : ça l’ouvre aussi.',
      'Tu as six essais, un par indice. Ton score est le nombre d’indices ouverts quand tu trouves.',
      'Après le sixième essai, la solution et la fiche du joueur s’affichent.',
      'De nouveaux profils chaque jour à minuit, heure de Paris. Les mêmes pour tout le monde, en français comme en anglais.',
    ],
    note: 'Les profils viennent de la base NBA d’Extra Pass : saison régulière depuis 1997-98, au moins 50 matchs et 25 minutes par match. Les pourcentages de tir sont arrondis.',
    liensTitre: 'Pour aller plus loin',
    lienTS: 'Comprendre le True Shooting (TS%)',
    lienMiDistance: 'Pourquoi le tir à mi-distance a presque disparu',
    charger: 'Chargement du profil…',
    noscript: 'Active JavaScript pour jouer.',
    indiceEnCours: (n: number) => `Indice ${n} sur ${NB_INDICES}`,
    indicesTous: 'Les six indices',
    reponseTitre: 'À toi de jouer',
    reponseAide: 'Une erreur ouvre l’indice suivant.',
    dernierEssai: 'C’est ton dernier essai.',
    passerAide: 'Pas d’idée ?',
    passer: (n: number) => `Passer et ouvrir l’indice ${n}`,
    passe: 'Passé',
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
    statsRepartition: 'Victoires par nombre d’indices',
    statsIndice: (n: number) => (n === 1 ? '1 indice' : `${n} indices`),
    statsNonTrouvees: (n: number) => `Parties non trouvées : ${n}`,
    statsVide: 'Aucune partie terminée pour l’instant. Ton premier résultat s’affichera ici.',
    statsNote: 'Tes statistiques restent dans ce navigateur, sans compte.',
    entrainement: 'Entraînement illimité',
    entrainementTitre: 'Entraînement',
    entrainementSuivant: 'Profil suivant',
    entrainementInfo: 'Mode entraînement : aucun résultat n’est ajouté aux statistiques du défi quotidien.',
    defiDuJour: 'Revenir au défi du jour',
    voirSolution: 'Voir la solution',
    confirmerSolution: 'Vraiment voir la solution ?',
    autreJeuTitre: 'Autre jeu',
    autreJeu: 'Le Portrait : la grille quotidienne d’attributs',
    placeholders: 'Tape le nom d’un joueur…',
    proposer: 'Proposer',
    pasDansListe: 'Choisis un joueur dans la liste.',
    dejaPropose: 'Tu as déjà proposé ce joueur.',
    faux: (nom: string) => `Ce n’est pas ${nom}.`,
    gagne: (nom: string) => `C’est ${nom} !`,
    perdu: (nom: string) => `C’était ${nom}.`,
    scoreGagne: (n: number) => `Trouvé à l’indice ${n} sur ${NB_INDICES}.`,
    scorePerdu: 'Pas trouvé en six essais.',
    partager: 'Partager mon résultat',
    copie: 'Copié !',
    autreJeuDuJour: 'Jouer au Portrait du jour',
    prochain: (temps: string) => `Prochain profil dans ${temps}, à minuit heure de Paris.`,
    nouveauDefi: 'Un nouveau profil est arrivé. Joue-le.',
    partage: (numero: number | null, choix: string, score: string, carres: string, url: string) =>
      `Extra Pass · ${numero === null ? 'Entraînement — Le Profil' : `Le Profil n° ${numero}`} · ${choix} · ${score}\n${carres}\n${url}`,
    ariaListe: 'Suggestions de joueurs',
  },
  en: {
    titre: 'The Stat Sheet',
    chapo:
      'A hidden player and season, six guesses. Every miss opens a new clue, from the most statistical to the most obvious.',
    commentTitre: 'How to play',
    etapes: [
      'Read the first clue, then guess a player.',
      'Wrong? The next clue opens. No idea? Pass: that opens it too.',
      'You get six guesses, one per clue. Your score is the number of clues open when you find him.',
      'After the sixth guess, you see the answer and the player’s card.',
      'New profiles every day at midnight, Paris time. The same for everyone, in English and in French.',
    ],
    note: 'Profiles come from Extra Pass’s NBA database: regular season from 1997-98, at least 50 games and 25 minutes per game. Shot percentages are rounded.',
    liensTitre: 'Go deeper',
    lienTS: 'Understand True Shooting (TS%)',
    lienMiDistance: 'Why the midrange shot has nearly vanished',
    charger: 'Loading today’s profile…',
    noscript: 'Turn on JavaScript to play.',
    indiceEnCours: (n: number) => `Clue ${n} of ${NB_INDICES}`,
    indicesTous: 'All six clues',
    reponseTitre: 'Make your guess',
    reponseAide: 'A miss opens the next clue.',
    dernierEssai: 'This is your last guess.',
    passerAide: 'No idea?',
    passer: (n: number) => `Pass and open clue ${n}`,
    passe: 'Passed',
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
    statsRepartition: 'Wins by number of clues',
    statsIndice: (n: number) => (n === 1 ? '1 clue' : `${n} clues`),
    statsNonTrouvees: (n: number) => `Games not found: ${n}`,
    statsVide: 'No finished game yet. Your first result will show up here.',
    statsNote: 'Your stats stay in this browser, with no account.',
    entrainement: 'Unlimited practice',
    entrainementTitre: 'Practice',
    entrainementSuivant: 'Next profile',
    entrainementInfo: 'Practice mode: results are not added to your daily challenge stats.',
    defiDuJour: 'Return to today’s challenge',
    voirSolution: 'Show the answer',
    confirmerSolution: 'Really show the answer?',
    autreJeuTitre: 'Another game',
    autreJeu: 'The Portrait: the daily attribute grid',
    placeholders: 'Type a player’s name…',
    proposer: 'Guess',
    pasDansListe: 'Pick a player from the list.',
    dejaPropose: 'You already guessed that player.',
    faux: (nom: string) => `Not ${nom}.`,
    gagne: (nom: string) => `It’s ${nom}!`,
    perdu: (nom: string) => `It was ${nom}.`,
    scoreGagne: (n: number) => `Found on clue ${n} of ${NB_INDICES}.`,
    scorePerdu: 'Not found in six guesses.',
    partager: 'Share my result',
    copie: 'Copied!',
    autreJeuDuJour: 'Play today’s Portrait',
    prochain: (temps: string) => `Next profile in ${temps}, at midnight Paris time.`,
    nouveauDefi: 'A new profile is out. Play it.',
    partage: (numero: number | null, choix: string, score: string, carres: string, url: string) =>
      `Extra Pass · ${numero === null ? 'Practice — The Stat Sheet' : `The Stat Sheet #${numero}`} · ${choix} · ${score}\n${carres}\n${url}`,
    ariaListe: 'Player suggestions',
  },
} as const;

export type Fin = 'gagne' | 'perdu';

// Un tour manqué par indice, dans l'ordre : l'identifiant du joueur proposé à tort, ou PASSE.
export const PASSE = 0;
export interface Etat {
  tours: number[];
  fin: Fin | null;
}

export const indicesOuverts = (etat: Etat) => Math.min(etat.tours.length + 1, NB_INDICES);

export const scoreCourt = (etat: Etat) => `${etat.fin === 'gagne' ? indicesOuverts(etat) : 'X'}/${NB_INDICES}`;

// 🟥 erreur, ⬛ indice passé, 🟩 trouvé, ⬜ indice resté fermé.
export const carresScore = ({ tours, fin }: Etat) =>
  [...tours.map((id) => (id === PASSE ? '⬛' : '🟥')), ...(fin === 'gagne' ? ['🟩'] : [])].join('').concat(
    '⬜'.repeat(NB_INDICES - tours.length - (fin === 'gagne' ? 1 : 0)),
  );

// Renvoie null si rien n'est sauvegardé, ou si la partie date de l'ancienne règle (indices et essais séparés).
export const lireEtat = (cle: string): Etat | null => {
  try {
    const etat = JSON.parse(localStorage.getItem(cle) ?? 'null') as Partial<Etat> | null;
    if (!Array.isArray(etat?.tours)) return null;
    const tours = etat.tours.filter((n) => typeof n === 'number').slice(0, NB_INDICES);
    return { tours, fin: tours.length >= NB_INDICES ? 'perdu' : etat.fin === 'gagne' ? 'gagne' : null };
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
  parIndices: number[]; // 6 entrées : index 0 = victoire avec 1 indice ouvert
}

export const statsVides = (): Stats => ({
  parties: 0,
  gagnees: 0,
  serie: 0,
  meilleureSerie: 0,
  dernierJour: 0,
  totalIndices: 0,
  parIndices: Array.from({ length: NB_INDICES }, () => 0),
});

export const lireStats = (cle: string): Stats => {
  try {
    const brut = localStorage.getItem(cle);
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
      parIndices: Array.from({ length: NB_INDICES }, (_, i) => n(s.parIndices?.[i])),
    };
  } catch {
    return statsVides();
  }
};

export const ecrireStats = (cle: string, stats: Stats) => {
  try {
    localStorage.setItem(cle, JSON.stringify(stats));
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
    s.parIndices[idx - 1] += 1;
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

// Pour les boutons qui terminent la partie : le premier appui demande confirmation, le second renvoie true.
// Sans second appui, le bouton reprend son libellé au bout de quatre secondes.
export const confirme = (bouton: HTMLButtonElement, question: string) => {
  if (bouton.textContent === question) return true;
  const libelle = bouton.textContent;
  bouton.textContent = question;
  window.setTimeout(() => {
    if (bouton.textContent === question) bouton.textContent = libelle;
  }, 4000);
  return false;
};
