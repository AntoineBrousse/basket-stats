// Temps restant avant minuit à Paris, l'heure à laquelle les deux jeux changent de joueur.
import type { Lang } from './format';

const secondesParis = (date: Date) => {
  const parties = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).formatToParts(date);
  const n = (type: string) => Number(parties.find((p) => p.type === type)?.value ?? 0);
  return n('hour') * 3600 + n('minute') * 60 + n('second');
};

// En millisecondes. Les deux jours de changement d'heure durent 23 ou 25 heures : on vise minuit,
// puis on corrige l'heure trouvée à l'arrivée.
export const avantMinuit = (maintenant = new Date()) => {
  const reste = (86400 - secondesParis(maintenant)) * 1000;
  const arrivee = secondesParis(new Date(maintenant.getTime() + reste));
  return reste + (arrivee > 43200 ? 86400 - arrivee : -arrivee) * 1000;
};

export const duree = (lang: Lang, ms: number) => {
  const total = Math.max(1, Math.ceil(ms / 60000));
  const heures = Math.floor(total / 60), minutes = total % 60;
  if (lang === 'fr') return heures ? `${heures} h ${String(minutes).padStart(2, '0')}` : `${minutes} min`;
  return heures ? `${heures}h ${minutes}m` : `${minutes}m`;
};

// Rappelle maj() toutes les 20 secondes, et dès que l'onglet redevient visible.
export const surveillerMinuit = (maj: () => void) => {
  window.setInterval(maj, 20_000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) maj(); });
};
