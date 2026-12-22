// L'écran de fin des deux jeux, dessiné par EcranFin.astro : ce que leurs scripts y écrivent.
import sansPhoto from './data/sans-photo.json'; // NBA.com n'a qu'une silhouette grise
import { ajouterDrapeau } from './drapeaux';
import type { Lang } from './format';
import { ajouterLogos, portrait, type Fait, type Fiche } from './profil';

export interface Reponse {
  id: number; // du joueur, chez NBA.com
  nom: string;
  titre: string; // « C’est Kobe Bryant ! »
  score: string;
  fiche: Fiche;
}

export const creer = <K extends keyof HTMLElementTagNameMap>(balise: K, classe = '', texte = '') => {
  const el = document.createElement(balise);
  if (classe) el.className = classe;
  el.textContent = texte;
  return el;
};

const remplir = (liste: HTMLElement, contenu: Fait[]) =>
  liste.replaceChildren(...contenu.map(({ label, valeur, pays }) => {
    const dd = creer('dd', '', valeur);
    if (pays) ajouterDrapeau(dd, pays);
    const fait = creer('div', 'fait');
    fait.append(creer('dt', '', label), dd);
    return fait;
  }));

// Renvoie la fonction qui montre la réponse, ou qui cache l'écran avec `null` tant que la partie dure.
export const ecranFin = (racine: HTMLElement, jeu: 'portrait' | 'profil', lang: Lang) => {
  const chercher = <T extends HTMLElement>(id: string) => racine.querySelector<T>(`#${jeu}-${id}`)!;
  const ecran = chercher('fin');
  const titre = chercher('fin-titre');
  const score = chercher('fin-score');
  const equipe = chercher('fin-reponse');
  const cadre = chercher('photo-bloc');
  const photo = chercher<HTMLImageElement>('photo');
  const tirs = chercher('fin-tirs') as HTMLElement | null; // Le Profil seulement
  let affiche = 0; // le joueur dont la photo est affichée, ou en route

  // Sans photo, le cadre montre le dos du maillot (classe sans-photo).
  photo.addEventListener('load', () => {
    photo.hidden = false;
    cadre.classList.remove('sans-photo');
  });
  photo.addEventListener('error', () => {
    photo.hidden = true;
    cadre.classList.add('sans-photo');
  });
  const changerPhoto = (id: number, nom: string) => {
    if (id === affiche) return;
    affiche = id;
    photo.hidden = true;
    cadre.classList.toggle('sans-photo', sansPhoto.includes(id));
    if (sansPhoto.includes(id)) {
      photo.removeAttribute('src'); // coupe la photo du joueur d'avant, si elle charge encore
      return;
    }
    photo.alt = lang === 'fr' ? `Portrait de ${nom}` : `Portrait of ${nom}`;
    photo.src = portrait(id).replace('260x190', '520x380'); // affichée en grand : version nette sur écran Retina
  };

  const afficherTirs = (zone: HTMLElement, parts: NonNullable<Fiche['tirs']>) => {
    const barre = creer('div', 'tirs-barre');
    barre.ariaHidden = 'true'; // les mêmes chiffres sont écrits dessous
    const liste = creer('ul', 'tirs-parts');
    for (const { label, valeur, part } of parts) {
      const morceau = creer('span');
      morceau.style.flexGrow = String(part);
      morceau.hidden = part === 0;
      barre.append(morceau);
      const li = creer('li');
      li.append(creer('strong', '', valeur), ` ${label}`);
      liste.append(li);
    }
    zone.replaceChildren(creer('p', 'tirs-titre', lang === 'fr' ? 'Répartition de ses tirs' : 'Shot mix'), barre, liste);
  };

  return (reponse: Reponse | null) => {
    ecran.hidden = !reponse;
    if (!reponse) return;
    const { nom, fiche } = reponse;
    const phrase = reponse.titre.replace(/ ([:!])/, '\u00a0$1').replace('..', '.'); // « C’était Tim Hardaway Jr. » finit déjà par un point
    const debutNom = phrase.indexOf(nom);
    titre.replaceChildren(phrase.slice(0, debutNom), creer('span', 'fin-nom', phrase.slice(debutNom)));
    score.textContent = reponse.score;
    const equipeSaison = creer('span');
    equipeSaison.append(creer('span', 'fin-equipe', fiche.equipes), ` ${fiche.saison}`);
    equipe.replaceChildren(equipeSaison);
    ajouterLogos(equipe, fiche.sigles, fiche.annee, true); // fond sombre, même de jour
    remplir(chercher('chiffres'), fiche.chiffres);
    remplir(chercher('faits'), fiche.faits);
    if (tirs && fiche.tirs) afficherTirs(tirs, fiche.tirs);
    cadre.dataset.decor = fiche.decor;
    const n = fiche.decor.length;
    cadre.style.setProperty('--echelle', String(n > 2 ? 1.86 / n : 1)); // un sigle est plus large que deux chiffres
    cadre.dataset.nom = nom.slice(nom.indexOf(' ') + 1);
    changerPhoto(reponse.id, nom);
  };
};
