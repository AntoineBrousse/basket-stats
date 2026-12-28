// « Plus grand et plus petit joueur NBA » : les chiffres que les deux pages tirent de extremes.json.
import extremes from './data/extremes.json';

export const grand = extremes.grands[0];
export const petit = extremes.petits[0];
// Les joueurs juste derrière le plus grand (même taille entre eux).
export const dauphins = extremes.grands.filter((j) => j.pouces === extremes.grands[1].pouces);
export const [grandActuel, ...grandsSuivants] = extremes.grands_actuels;
export const vedette = grandsSuivants.reduce((a, b) => (b.points > a.points ? b : a));
// Les seconds de la saison : la taille juste sous le plus grand actuel.
export const seconds = grandsSuivants.filter((j) => j.pouces === grandsSuivants[0].pouces);
export const petitsActuels = extremes.petits_actuels.filter((j) => j.pouces === extremes.petits_actuels[0].pouces);
export const suivantsPetits = extremes.petits_actuels.filter((j) => j.pouces !== extremes.petits_actuels[0].pouces);
export const { ecart } = extremes;
export const ecartCm = ecart.grand.cm - ecart.petit.cm;
export const pic7 = extremes.saisons.reduce((a, b) => (b.sept_pieds > a.sept_pieds ? b : a));
export const pic6 = extremes.saisons.reduce((a, b) => (b.sous_six > a.sous_six ? b : a));
export const actuelle = extremes.saisons.at(-1)!;
