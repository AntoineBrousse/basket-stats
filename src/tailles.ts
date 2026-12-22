// « Quel joueur NBA fait ta taille ? » : conversions et réponses, partagées par la page (au build) et le simulateur.
// Tout se compte en pouces, comme les tailles officielles de la NBA.
import donnees from './data/tailles.json';
import { nombre, saison, type Lang } from './format';

export type Taille = (typeof donnees.tailles)[number];
export type Unite = 'cm' | 'pi';

export const enPouces = (cm: number) => Math.round(cm / 2.54);
export const enCm = (pouces: number) => Math.round(pouces * 2.54);

export const metres = (lang: Lang, cm: number) => `${nombre(lang, cm / 100, 2)}\u00a0m`;
export const pieds = (pouces: number) => `${Math.floor(pouces / 12)}'${pouces % 12}"`;
// L'unité du lecteur d'abord : 1,80 m en français, 5'11" en anglais.
export const affiche = (unite: Unite, lang: Lang, pouces: number) => (unite === 'cm' ? metres(lang, enCm(pouces)) : pieds(pouces));

// Le curseur du simulateur et les barres au-dessus partagent la même échelle, en centimètres.
export const CURSEUR = { min: 150, max: 235 };

export const parTaille = (pouces: number): Taille | undefined => donnees.tailles.find((t) => t.pouces === pouces);

// La taille la plus proche déjà vue en NBA (la même si elle existe).
export const plusProche = (pouces: number): Taille =>
  donnees.tailles.reduce((a, b) => (Math.abs(b.pouces - pouces) < Math.abs(a.pouces - pouces) ? b : a));

const total = donnees.tailles.reduce((n, t) => n + t.derniere, 0);
export const plusPetits = (pouces: number) => donnees.tailles.filter((t) => t.pouces < pouces).reduce((n, t) => n + t.derniere, 0);

export const derniere = saison(donnees.derniere_saison);
export const enCours = saison(donnees.saison_en_cours);

// « 1996-2010 » : années de début et de fin de carrière.
export const carriere = (de: number, a: number) => `${de}-${a + 1}`;

export interface Reponse {
  pouces: number; // taille de la réponse : celle du lecteur, ou la plus proche déjà vue
  saisie: string; // la taille entrée par le lecteur, dans son unité
  arrondi: string; // la même au pouce près, quand il compte en centimètres
  avis: string; // taille jamais vue en NBA
  nombre: string;
  vedette: { id: number; nom: string; detail: string };
  rang: string;
  histoire: { id: number; nom: string; points: string }[];
  titreActuels: string;
  actuels: string[]; // les premiers, par points marqués cette saison
  autres: string[]; // les suivants, à déplier
  voirAutres: string;
}

const MONTRES = 8; // joueurs de la saison en cours visibles sans déplier

// `cm` : la taille telle que le lecteur l'a entrée, pour ne pas lui répondre 2,39 m quand il tape 240.
export const reponse = (lang: Lang, unite: Unite, cm: number): Reponse => {
  const pouces = enPouces(cm);
  const saisie = unite === 'cm' ? metres(lang, cm) : pieds(pouces);
  const fr = lang === 'fr';
  const n = (v: number, d = 0) => nombre(lang, v, d);
  const t = plusProche(pouces);
  const ici = affiche(unite, lang, t.pouces);
  const m = t.meilleur;
  const h = t.histoire[0];
  const petits = plusPetits(pouces);
  // Pas de bouton pour un seul nom de plus.
  const montres = t.actuels.length > MONTRES + 1 ? MONTRES : t.actuels.length;
  const reste = t.actuels.length - montres;
  return {
    pouces: t.pouces,
    saisie,
    arrondi: unite === 'cm' ? `≈\u00a0${pieds(pouces)}` : '',
    avis: t.pouces === pouces ? '' : fr
      ? `Personne n’a jamais joué en NBA à ${saisie}. La taille la plus proche\u00a0: ${ici}.`
      : `No one has ever played in the NBA at ${saisie}. The closest height: ${ici}.`,
    nombre: fr
      ? `${n(t.total)} joueur${t.total > 1 ? 's' : ''} de ${ici} depuis 1946`
      : `${n(t.total)} player${t.total > 1 ? 's' : ''} at ${ici} since 1946`,
    vedette: m
      ? { id: m.id, nom: m.nom, detail: fr ? `Meilleur marqueur à cette taille en ${derniere}\u00a0: ${n(m.points, 1)} points par match` : `Top scorer at this height in ${derniere}: ${n(m.points, 1)} points per game` }
      : { id: h.id, nom: h.nom, detail: fr ? `Meilleur marqueur de l’histoire à cette taille, ${carriere(h.de, h.a)}` : `All-time top scorer at this height, ${carriere(h.de, h.a)}` },
    rang: petits === 0
      ? fr ? `En ${derniere}, aucun joueur NBA n’était plus petit que toi.` : `In ${derniere}, no NBA player was shorter than you.`
      : petits === total
        ? fr ? `En ${derniere}, tu aurais dépassé tous les joueurs NBA.` : `In ${derniere}, you’d have been taller than every NBA player.`
        : fr ? `En ${derniere}, tu aurais dépassé ${n(petits)} joueur${petits > 1 ? 's' : ''} NBA sur ${n(total)}.` : `In ${derniere}, you’d have been taller than ${n(petits)} of ${n(total)} NBA players.`,
    histoire: t.histoire.map((j) => ({ id: j.id, nom: j.nom, points: `${n(j.points)} points` })),
    titreActuels: fr
      ? t.actuels.length ? `En ${enCours}\u00a0: ${n(t.actuels.length)} joueur${t.actuels.length > 1 ? 's' : ''}` : `En ${enCours}\u00a0: personne`
      : t.actuels.length ? `In ${enCours}: ${n(t.actuels.length)} player${t.actuels.length > 1 ? 's' : ''}` : `In ${enCours}: no one`,
    actuels: t.actuels.slice(0, montres),
    autres: t.actuels.slice(montres),
    voirAutres: fr ? `Voir les ${n(reste)} autres` : `Show ${n(reste)} more`,
  };
};
