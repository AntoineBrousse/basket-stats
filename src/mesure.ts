// Compte les pages vues, les parties jouées et l'usage des simulateurs, sans cookie ni identifiant de visiteur.
// Les messages arrivent au Worker (journal/src/evenements.ts), qui refuse tout ce qui sort des valeurs prévues.
// Ce qui part d'ici est décrit dans les mentions légales : changer les deux ensemble.
import type { Choix } from './profil';

const ADRESSE = '/evenement';
const CLE = 'extrapass:mesure'; // « non » : ce navigateur n'envoie rien

export const mesureRefusee = () => {
  try {
    return localStorage.getItem(CLE) === 'non';
  } catch {
    return false;
  }
};

export const changerMesure = (accepter: boolean) => {
  try {
    if (accepter) localStorage.removeItem(CLE);
    else localStorage.setItem(CLE, 'non');
  } catch {
    // navigation privée : le bouton relit le réglage et montre qu'il n'a pas changé
  }
};

const envoyer = (message: object) => {
  // Seulement sur le vrai site, pas en développement, et pas depuis un navigateur piloté par un programme.
  if (location.hostname !== new URL(import.meta.env.SITE).hostname || navigator.webdriver || mesureRefusee()) return;
  try {
    navigator.sendBeacon(ADRESSE, JSON.stringify(message));
  } catch {
    // jamais au prix de la page ou de la partie
  }
};

export const mesurerPage = () => {
  let referent = '';
  try {
    referent = new URL(document.referrer).hostname; // le site d'où vient la visite, sans la page précise
  } catch {
    // arrivée directe
  }
  // Une arrivée : on vient d'ailleurs que du site. Recharger ou revenir en arrière n'en est pas une.
  const navigation = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined;
  const arrivee = referent !== location.hostname && (navigation?.type ?? 'navigate') === 'navigate';
  envoyer({ type: 'page', chemin: location.pathname, arrivee, referent });
};

export interface Partie {
  jeu: 'profil' | 'portrait';
  langue: 'fr' | 'en';
  entrainement: boolean;
  choix: Choix;
}

const decrire = ({ jeu, langue, entrainement, choix }: Partie) => ({
  jeu, langue, mode: entrainement ? 'entrainement' : 'quotidien', groupe: choix.groupe, niveau: choix.niveau,
});

// Au premier essai, ou au premier indice passé : ouvrir la page d'un jeu ne suffit pas.
export const mesurerDebut = (partie: Partie) => envoyer({ type: 'debut', ...decrire(partie) });

// `essais` : l'indice atteint au Profil (1 à 6), le nombre de joueurs proposés au Portrait.
export const mesurerFin = (partie: Partie, resultat: 'gagne' | 'perdu' | 'revele', essais: number) =>
  envoyer({ type: 'fin', ...decrire(partie), resultat, essais });

// Simulateurs : la première fois qu'une action a lieu sur la page (une date entrée, un joueur cherché…), jamais la valeur.
export type Outil = 'anniversaire' | 'taille';
export type Action = 'date' | 'joueur' | 'annee' | 'partage' | 'lien' | 'taille';
const faites = new Set<string>();
export const mesurerOutil = (outil: Outil, langue: 'fr' | 'en', action: Action) => {
  if (faites.has(outil + action)) return;
  faites.add(outil + action);
  envoyer({ type: 'outil', outil, langue, action });
};
