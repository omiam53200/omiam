// Compteur de visites : reçoit {p: chemin, s: source} envoyé par site/stats.js
// et enregistre une visite anonyme (date + page + source). Rien d'autre n'est conservé.
import { getStore } from '@netlify/blobs';
import { PAGES, SOURCES, jourParis, estRobot } from '../lib/stats-commun.mjs';

const vide = (code = 204) => new Response(null, { status: code, headers: { 'Cache-Control': 'no-store' } });

export async function enregistrer(req, store) {
  if (req.method !== 'POST') return vide(405);
  if (estRobot(req.headers.get('user-agent'))) return vide();
  const site = req.headers.get('sec-fetch-site');
  if (site && site !== 'same-origin') return vide(403);          // seulement depuis les pages du site
  const texte = await req.text();
  if (texte.length > 300) return vide(413);
  let donnees;
  try { donnees = JSON.parse(texte); } catch { return vide(400); }
  const page = PAGES[String(donnees.p || '')];
  if (!page) return vide();                                       // page inconnue : ignorée sans erreur
  const src = SOURCES.includes(String(donnees.s || '')) ? donnees.s : '-';
  const cle = `v/${jourParis()}/${page}/${src}/${crypto.randomUUID()}`;
  await store.set(cle, '1');
  return vide();
}

export default async (req) => enregistrer(req, getStore({ name: 'statistiques', consistency: 'strong' }));
export const config = { path: '/api/vue' };
