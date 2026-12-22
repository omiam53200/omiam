// Outils communs au compteur de visites et au tableau de bord.
// Aucune donnée personnelle : ni adresse IP, ni cookie, ni identifiant de visiteur.

// Pages comptées : chemin -> libellé. Tout autre chemin est ignoré.
export const PAGES = {
  '/': 'accueil', '/index.html': 'accueil', '/index': 'accueil',
  '/carte.html': 'carte', '/carte': 'carte',
  '/infos.html': 'infos', '/infos': 'infos',
  '/tarifs-9ac437.html': 'tarifs', '/tarifs-9ac437': 'tarifs',
};
export const LIBELLES = { accueil: 'Accueil', carte: 'La carte', infos: 'Infos & contact', tarifs: 'Prix (QR code)' };
// Origine du scan (paramètre ?src= sur les futurs QR codes) : liste fermée.
export const SOURCES = ['table', 'vitrine', 'comptoir', 'tablette', 'flyer'];
export const CONSERVATION_JOURS = 395; // ≈ 13 mois (recommandation CNIL : 25 mois maximum)

// Date du jour à Paris, au format AAAA-MM-JJ
export function jourParis(d = new Date()) {
  return new Intl.DateTimeFormat('fr-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
}
export function decaler(jour, n) {
  const d = new Date(jour + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10);
}
const ROBOTS = /bot|crawl|spider|slurp|preview|monitor|headless|lighthouse|curl|wget|python|httpclient|facebookexternalhit|whatsapp/i;
export function estRobot(ua) { return !ua || ROBOTS.test(ua); }
