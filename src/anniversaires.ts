// « Quel joueur NBA est né le même jour que toi ? » : réponses partagées par la page (au build) et le simulateur.
import donnees from './data/anniversaires.json';
import { nombre, saison, type Lang } from './format';

// [id, nom, naissance (AAAA-MM-JJ), points, matchs, première saison, dernière saison], du meilleur marqueur au moins bon.
export type Joueur = [number, string, string, number, number, number, number];
export const JOUEURS = donnees.joueurs as Joueur[];
export const EN_COURS = donnees.saison_en_cours;
export const actif = (j: Joueur) => j[6] === EN_COURS;
export const VEDETTES = donnees.vedettes.map((id) => JOUEURS.find((j) => j[0] === id)!); // stars actuelles
export const LEGENDES = JOUEURS.filter((j) => !actif(j)).slice(0, VEDETTES.length); // meilleurs marqueurs retraités
const ACTIFS = JOUEURS.filter(actif);

export const MOIS = {
  fr: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
};
export const JOURS_DU_MOIS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

const cle = (mois: number, jour: number) => `${String(mois).padStart(2, '0')}-${String(jour).padStart(2, '0')}`;
const PAR_JOUR = new Map<string, Joueur[]>();
for (const j of JOUEURS) {
  const k = j[2].slice(5);
  if (!PAR_JOUR.has(k)) PAR_JOUR.set(k, []);
  PAR_JOUR.get(k)!.push(j);
}
export const nesLe = (mois: number, jour: number) => PAR_JOUR.get(cle(mois, jour)) ?? [];
export const JOURS = [...PAR_JOUR.entries()].map(([k, l]) => ({ mois: Number(k.slice(0, 2)), jour: Number(k.slice(3)), joueurs: l }));

// « 27 décembre », « 1er janvier », « December 27 » ; avec l'année : « 30 décembre 1984 », « December 30, 1984 ».
export const jourTexte = (lang: Lang, mois: number, jour: number, annee?: number) => lang === 'fr'
  ? `${jour === 1 ? '1er' : jour} ${MOIS.fr[mois - 1]}${annee ? ` ${annee}` : ''}`
  : `${MOIS.en[mois - 1]} ${jour}${annee ? `, ${annee}` : ''}`;
export const naissance = (lang: Lang, j: Joueur) => {
  const [a, m, d] = j[2].split('-').map(Number);
  return jourTexte(lang, m, d, a);
};
// « un 27 décembre » / « on December 27 »
export const unJour = (lang: Lang, mois: number, jour: number) => (lang === 'fr' ? `un ${jourTexte(lang, mois, jour)}` : `on ${jourTexte(lang, mois, jour)}`);

// Recherche d'un joueur par son nom, sans accents ni majuscules : « doncic » trouve Luka Dončić.
const sansAccent = (t: string) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const NOMS = JOUEURS.map((j) => ' ' + sansAccent(j[1]).replace(/[^a-z0-9]+/g, ' '));
export const cherche = (texte: string, max = 8): Joueur[] => {
  const mots = sansAccent(texte).split(/[^a-z0-9]+/).filter(Boolean);
  if (!mots.length) return [];
  const trouves: Joueur[] = [];
  // Chaque mot tapé doit commencer un mot du nom. La liste est triée par points : les plus connus d'abord.
  for (let i = 0; i < JOUEURS.length && trouves.length < max; i++) if (mots.every((m) => NOMS[i].includes(' ' + m))) trouves.push(JOUEURS[i]);
  return trouves;
};
export const joueur = (id: number) => JOUEURS.find((j) => j[0] === id);

export interface Ligne { id: number; nom: string; actif: boolean; detail: string; points: string }
export interface Reponse {
  date: string;
  nombre: string;
  vedette: { id: number; nom: string; ne: string; detail: string };
  titre: string;
  repli: string; // aucun joueur en activité ce jour-là : on montre l'histoire
  liste: Ligne[];
  autres: Ligne[];
  voirAutres: string;
  histoire: Ligne[]; // filtre coché : les meilleurs marqueurs anciens, sous la liste
  jumeau?: { id: number; nom: string; detail: string };
  age: string; // avec l'année : combien de joueurs en activité sont plus jeunes que le lecteur
}

const MONTRES = 8;
const ligne = (lang: Lang, j: Joueur): Ligne => ({
  id: j[0], nom: j[1], actif: actif(j),
  detail: `${lang === 'fr' ? 'né en' : 'born'} ${j[2].slice(0, 4)} · ${saison(j[5])} ${lang === 'fr' ? 'à' : 'to'} ${saison(j[6])}`,
  points: `${nombre(lang, j[3])} pts`,
});

// Le joueur né le plus près de la date du lecteur, avant ou après ; à égalité, le meilleur marqueur.
const jumeau = (lang: Lang, mois: number, jour: number, annee: number) => {
  const t = Date.UTC(annee, mois - 1, jour);
  let meilleur = JOUEURS[0], distance = Infinity;
  for (const j of JOUEURS) {
    const e = Math.abs(Date.parse(j[2]) - t);
    if (e < distance) { distance = e; meilleur = j; } // la liste est triée par points : la première trouvée gagne
  }
  const jours = Math.round(distance / 864e5), avant = Date.parse(meilleur[2]) < t;
  // Au-delà de deux ans (lecteur né après le plus jeune joueur), l'écart se dit en années.
  const ans = jours >= 730 ? Math.round(jours / 365.25) : 0;
  const ecart = lang === 'fr'
    ? ans ? `${nombre(lang, ans)} ans` : `${nombre(lang, jours)} jour${jours > 1 ? 's' : ''}`
    : ans ? `${nombre(lang, ans)} years` : `${nombre(lang, jours)} day${jours > 1 ? 's' : ''}`;
  const detail = lang === 'fr'
    ? `Né le ${naissance(lang, meilleur)}, ${jours === 0 ? 'le même jour que toi' : `${ecart} ${avant ? 'avant' : 'après'} toi`}`
    : `Born ${naissance(lang, meilleur)}, ${jours === 0 ? 'the very same day as you' : `${ecart} ${avant ? 'before' : 'after'} you`}`;
  return { id: meilleur[0], nom: meilleur[1], detail };
};

// `choisi` : le joueur cherché par son nom, mis en vedette s'il est né ce jour-là.
// « 366 joueurs NBA en activité sur 501 sont plus jeunes que toi » : la phrase ne dit rien du genre du lecteur.
const plusJeunes = (lang: Lang, t: number) => {
  const k = ACTIFS.filter((j) => Date.parse(j[2]) > t).length, total = ACTIFS.length;
  const n = (v: number) => nombre(lang, v);
  if (k === total) return lang === 'fr' ? 'Tous les joueurs NBA en activité sont plus jeunes que toi.' : 'Every active NBA player is younger than you.';
  if (k === 0) return lang === 'fr' ? 'Tous les joueurs NBA en activité sont plus âgés que toi.' : 'Every active NBA player is older than you.';
  return lang === 'fr'
    ? `${n(k)} joueur${k > 1 ? 's' : ''} NBA en activité sur ${n(total)} ${k > 1 ? 'sont plus jeunes' : 'est plus jeune'} que toi.`
    : `${n(k)} of ${n(total)} active NBA players ${k > 1 ? 'are' : 'is'} younger than you.`;
};

export const reponse = (lang: Lang, mois: number, jour: number, annee: number | undefined, filtre: boolean, choisi?: number): Reponse => {
  const fr = lang === 'fr';
  const n = (v: number) => nombre(lang, v);
  const tous = nesLe(mois, jour), actifs = tous.filter(actif);
  const repli = filtre && actifs.length === 0;
  const l = filtre && !repli ? actifs : tous;
  const v = tous.find((j) => j[0] === choisi) ?? l[0];
  const quand = unJour(lang, mois, jour);
  const montres = l.length > MONTRES + 1 ? MONTRES : l.length;
  return {
    date: jourTexte(lang, mois, jour),
    nombre: fr ? `${n(tous.length)} joueurs NBA nés ${quand}` : `${n(tous.length)} NBA players born ${quand}`,
    vedette: {
      id: v[0], nom: v[1], ne: fr ? `Né le ${naissance(lang, v)}` : `Born ${naissance(lang, v)}`,
      detail: fr ? `${n(v[3])} points en ${n(v[4])} matchs de saison régulière` : `${n(v[3])} points in ${n(v[4])} regular-season games`,
    },
    titre: filtre && !repli
      ? fr ? `Nés ${quand}\u00a0: ${n(actifs.length)} en activité` : `Born ${quand}: ${n(actifs.length)} active`
      : fr ? `Nés ${quand}` : `Born ${quand}`,
    repli: repli ? (fr ? `Aucun joueur en activité n’est né ${quand}. Voici ceux de toute l’histoire.` : `No active player was born ${quand}. Here are the all-time ones.`) : '',
    liste: l.slice(0, montres).map((j) => ligne(lang, j)),
    autres: l.slice(montres).map((j) => ligne(lang, j)),
    voirAutres: fr ? `Voir les ${n(l.length - montres)} autres` : `Show ${n(l.length - montres)} more`,
    histoire: filtre && !repli ? tous.filter((j) => !actif(j)).slice(0, 3).map((j) => ligne(lang, j)) : [],
    jumeau: annee ? jumeau(lang, mois, jour, annee) : undefined,
    age: annee ? plusJeunes(lang, Date.UTC(annee, mois - 1, jour)) : '',
  };
};
