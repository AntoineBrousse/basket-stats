// Drapeaux des pays de la base NBA. Les clés sont les noms de pays de NBA.com, les valeurs les fichiers de public/drapeaux/.
// Ils viennent de flag-icons 7.9.0, dossier flags/4x3 (licence MIT, à côté d'eux). Ceux de plus de 6 Ko ont été
// allégés avec svgo, coordonnées arrondies à l'unité. La RD Congo s'appelle « DRC », comme dans les données des jeux.
const CODES: Record<string, string> = {
  Angola: 'ao', 'Antigua and Barbuda': 'ag', Argentina: 'ar', Australia: 'au', Austria: 'at',
  Bahamas: 'bs', Belgium: 'be', Belize: 'bz', 'Bosnia and Herzegovina': 'ba', Brazil: 'br',
  'British Virgin Islands': 'vg', Bulgaria: 'bg', 'Cabo Verde': 'cv', Cameroon: 'cm', Canada: 'ca',
  Congo: 'cg',
  China: 'cn', Colombia: 'co', Croatia: 'hr', Cuba: 'cu', 'Czech Republic': 'cz',
  DRC: 'cd', Denmark: 'dk', 'Dominican Republic': 'do',
  Egypt: 'eg', Estonia: 'ee', Finland: 'fi', France: 'fr', Gabon: 'ga', Georgia: 'ge', Germany: 'de',
  Ghana: 'gh', Greece: 'gr', Guinea: 'gn', Haiti: 'ht', Iran: 'ir', Ireland: 'ie', Israel: 'il',
  Italy: 'it', Jamaica: 'jm', Japan: 'jp', Latvia: 'lv', Lebanon: 'lb', Lithuania: 'lt', Macedonia: 'mk',
  Mali: 'ml', Mexico: 'mx', Montenegro: 'me', Netherlands: 'nl', 'New Zealand': 'nz', Nicaragua: 'ni',
  Nigeria: 'ng', Norway: 'no', Panama: 'pa', Poland: 'pl', Portugal: 'pt', 'Puerto Rico': 'pr',
  Romania: 'ro', Russia: 'ru', 'Saint Lucia': 'lc', Scotland: 'gb-sct', Senegal: 'sn', Serbia: 'rs',
  Slovenia: 'si', 'South Korea': 'kr', 'South Sudan': 'ss', Spain: 'es', 'St. Vincent & Grenadines': 'vc',
  Sudan: 'sd', Sweden: 'se', Switzerland: 'ch', Tanzania: 'tz', 'Trinidad and Tobago': 'tt', Tunisia: 'tn',
  Turkey: 'tr', 'US Virgin Islands': 'vi', USA: 'us', Ukraine: 'ua', 'United Kingdom': 'gb', Uruguay: 'uy',
  Venezuela: 've',
};

// Place le drapeau avant le nom du pays, déjà écrit dans `conteneur`. Pour un pays inconnu, rien ne change.
export const ajouterDrapeau = (conteneur: HTMLElement, pays: string) => {
  const code = CODES[pays];
  if (!code) return;
  const image = document.createElement('img');
  image.className = 'drapeau';
  image.width = 24;
  image.height = 18;
  image.alt = ''; // le nom est écrit juste à côté
  image.src = `${import.meta.env.BASE_URL.replace(/\/?$/, '/')}drapeaux/${code}.svg`;
  image.addEventListener('error', () => image.remove());
  conteneur.prepend(image);
};
