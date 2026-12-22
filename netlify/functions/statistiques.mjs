// Tableau de bord privé des visites : https://<site>/statistiques
// Protégé par identifiant + mot de passe stockés UNIQUEMENT dans les variables
// d'environnement Netlify STATS_USER et STATS_PASSWORD (jamais dans le dépôt).
import { getStore } from '@netlify/blobs';
import { createHash, timingSafeEqual } from 'node:crypto';
import { LIBELLES, SOURCES, CONSERVATION_JOURS, jourParis, decaler } from '../lib/stats-commun.mjs';

const ENTETES = {
  'Content-Type': 'text/html; charset=utf-8',
  'Cache-Control': 'no-store',
  'X-Robots-Tag': 'noindex, nofollow, noarchive',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'no-referrer',
  'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
};
const echap = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const h = (s) => createHash('sha256').update(String(s)).digest();
const egal = (a, b) => timingSafeEqual(h(a), h(b));
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

function page(titre, corps, code = 200, extra = {}) {
  return new Response(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>${echap(titre)}</title></head>
<body style="margin:0;background:#FEF5EC;color:#16213E;font-family:system-ui,-apple-system,'Segoe UI',sans-serif">
<header style="background:#16213E;color:#FBF3E6;padding:18px 24px"><div style="max-width:1100px;margin:0 auto;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:baseline">
<strong style="font-size:22px">O'miam — statistiques de visite</strong><span style="color:#D9B78F;font-size:14px">Privé · mesure anonyme, sans cookie</span></div></header>
<main style="max-width:1100px;margin:0 auto;padding:24px">${corps}</main></body></html>`, { status: code, headers: { ...ENTETES, ...extra } });
}

export async function verifierAcces(req, env) {
  const user = env.STATS_USER, pass = env.STATS_PASSWORD;
  if (!user || !pass) return page('Non configuré', '<p>Le tableau de bord n\'est pas encore configuré (variables STATS_USER et STATS_PASSWORD absentes dans Netlify). Il reste fermé.</p>', 503);
  const auth = req.headers.get('authorization') || '';
  let ok = false;
  if (auth.startsWith('Basic ')) {
    let dec = '';
    try { dec = atob(auth.slice(6)); } catch { dec = ''; }
    const i = dec.indexOf(':');
    if (i > 0) { const okU = egal(dec.slice(0, i), user); const okP = egal(dec.slice(i + 1), pass); ok = okU && okP; }
  }
  if (ok) return null;
  await pause(1500); // ralentit les essais de mots de passe
  return page('Accès refusé', '<p>Identifiant ou mot de passe requis.</p>', 401, { 'WWW-Authenticate': 'Basic realm="Statistiques O\'miam", charset="UTF-8"' });
}

async function listerTout(store, prefix) {
  const cles = [];
  for await (const lot of store.list({ prefix, paginate: true })) for (const b of lot.blobs) cles.push(b.key);
  return cles;
}

// Regroupe les visites brutes des jours passés en un résumé par jour, puis purge au-delà de 13 mois.
export async function consolider(store, aujourdhui) {
  const brutes = await listerTout(store, 'v/');
  const parJour = {}; const duJour = {};
  for (const k of brutes) {
    const [, jour, pg, src] = k.split('/');
    const cible = jour === aujourdhui ? duJour : (parJour[jour] ||= { cles: [], c: {} }).c;
    const id = `${pg}|${src}`; cible[id] = (cible[id] || 0) + 1;
    if (jour !== aujourdhui) parJour[jour].cles.push(k);
  }
  for (const [jour, { cles, c }] of Object.entries(parJour)) {
    const ancien = (await store.get(`j/${jour}`, { type: 'json' })) || {};
    for (const [id, n] of Object.entries(c)) ancien[id] = (ancien[id] || 0) + n;
    await store.setJSON(`j/${jour}`, ancien);
    for (const k of cles) await store.delete(k);
  }
  const limite = decaler(aujourdhui, -CONSERVATION_JOURS);
  for (const k of await listerTout(store, 'j/')) if (k.slice(2) < limite) await store.delete(k);
  return duJour;
}

export async function donnees(store, aujourdhui) {
  const duJour = await consolider(store, aujourdhui);
  const jours = {};
  for (const k of await listerTout(store, 'j/')) jours[k.slice(2)] = (await store.get(k, { type: 'json' })) || {};
  jours[aujourdhui] = duJour;
  return jours;
}

function somme(jours, debut, fin, filtre = () => true) {
  let t = 0;
  for (const [j, c] of Object.entries(jours)) if (j >= debut && j <= fin) for (const [id, n] of Object.entries(c)) if (filtre(id)) t += n;
  return t;
}

export function rendre(jours, aujourdhui) {
  const pages = Object.keys(LIBELLES);
  const d7 = decaler(aujourdhui, -6), d30 = decaler(aujourdhui, -29), d365 = decaler(aujourdhui, -364);
  const carte = (titre, val, sous) => `<div style="background:#fff;border:1.5px solid #EBDCC6;border-radius:16px;padding:16px 18px"><div style="font-size:14px;color:#4A5470">${titre}</div><div style="font-size:34px;font-weight:700">${val}</div><div style="font-size:13px;color:#7A5C38">${sous}</div></div>`;
  const deQR = (id) => id.startsWith('tarifs|');
  let html = `<h1 style="font-size:28px;margin:0 0 6px">Vue d'ensemble</h1><p style="margin:0 0 18px;color:#4A5470">Mise à jour à chaque ouverture de cette page · jour en cours : ${echap(aujourdhui)}</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:28px">
${carte('Pages vues aujourd\'hui', somme(jours, aujourdhui, aujourdhui), 'toutes pages')}
${carte('7 derniers jours', somme(jours, d7, aujourdhui), 'pages vues')}
${carte('30 derniers jours', somme(jours, d30, aujourdhui), 'pages vues')}
${carte('Scans du QR code (30 j)', somme(jours, d30, aujourdhui, deQR), 'visites de la page des prix')}
</div>`;
  // Par page
  html += `<h2 style="font-size:22px">Par page</h2><table style="border-collapse:collapse;width:100%;background:#fff;font-size:15px;margin-bottom:28px"><thead><tr style="background:#16213E;color:#fff"><th style="text-align:left;padding:8px">Page</th><th style="padding:8px">Aujourd'hui</th><th style="padding:8px">7 jours</th><th style="padding:8px">30 jours</th><th style="padding:8px">12 mois</th></tr></thead><tbody>`;
  pages.forEach((p, i) => {
    const f = (id) => id.startsWith(p + '|');
    html += `<tr style="background:${i % 2 ? '#F2F2F2' : '#fff'}"><td style="padding:8px;font-weight:600">${echap(LIBELLES[p])}</td>${[aujourdhui, d7, d30, d365].map((deb) => `<td style="padding:8px;text-align:center">${somme(jours, deb, aujourdhui, f)}</td>`).join('')}</tr>`;
  });
  html += '</tbody></table>';
  // Origine des scans (si les QR codes portent ?src=)
  const srcs = SOURCES.map((s) => [s, somme(jours, d30, aujourdhui, (id) => id === `tarifs|${s}`)]).filter(([, n]) => n > 0);
  if (srcs.length) html += `<h2 style="font-size:22px">Origine des scans (30 jours)</h2><p>${srcs.map(([s, n]) => `${echap(s)} : <strong>${n}</strong>`).join(' · ')}</p>`;
  // 30 derniers jours, barres
  const lignes = []; let max = 1;
  for (let k = 29; k >= 0; k--) { const j = decaler(aujourdhui, -k); const t = somme(jours, j, j); const q = somme(jours, j, j, deQR); max = Math.max(max, t); lignes.push([j, t, q]); }
  html += `<h2 style="font-size:22px">Jour par jour (30 jours)</h2><div style="background:#fff;border:1.5px solid #EBDCC6;border-radius:16px;padding:14px 16px">`;
  for (const [j, t, q] of lignes) {
    const dt = new Date(j + 'T12:00:00Z').toLocaleDateString('fr-FR', { weekday: 'short', day: '2-digit', month: '2-digit', timeZone: 'UTC' });
    html += `<div style="display:flex;align-items:center;gap:10px;font-size:14px;margin:3px 0"><span style="width:92px;color:#4A5470">${echap(dt)}</span><span style="flex:1;background:#F2F2F2;border-radius:6px;height:16px;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:${(t / max * 100).toFixed(1)}%;background:#16213E;border-radius:6px"></span><span style="position:absolute;left:0;top:0;bottom:0;width:${(q / max * 100).toFixed(1)}%;background:#B8936B;border-radius:6px"></span></span><span style="width:110px;text-align:right">${t} <span style="color:#7A5C38">(QR ${q})</span></span></div>`;
  }
  html += `<p style="font-size:13px;color:#4A5470;margin:10px 0 0">Bleu nuit : toutes les pages · caramel : page des prix (scans du QR code).</p></div>
<p style="font-size:13px;color:#4A5470;margin-top:24px">Mesure anonyme : aucune adresse IP, aucun cookie, aucun identifiant de visiteur n'est enregistré ; les visiteurs qui ont activé « Ne pas suivre » ne sont pas comptés, ni les robots connus. Conservation : 13 mois.</p>`;
  return html;
}

export async function tableau(req, store, env) {
  const refus = await verifierAcces(req, env);
  if (refus) return refus;
  const auj = jourParis();
  return page('Statistiques O\'miam', rendre(await donnees(store, auj), auj));
}

export default async (req) => tableau(req, getStore({ name: 'statistiques', consistency: 'strong' }),
  { STATS_USER: Netlify.env.get('STATS_USER'), STATS_PASSWORD: Netlify.env.get('STATS_PASSWORD') });
export const config = { path: ['/statistiques', '/statistiques/'] };
