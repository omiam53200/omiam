#!/usr/bin/env python3
"""Fabrique la page des prix (site/tarifs-9ac437.html) à partir du tableau des tarifs.

Usage :
  python3 outils/generer_tarifs.py donnees/tarifs.csv          # depuis un fichier
  python3 outils/generer_tarifs.py https://docs.google.com/...  # depuis le Google Sheet publié (CSV)

Colonnes attendues (1re ligne) : Rubrique, Sous-rubrique, Produit, Prix, Note
- Une ligne sans Produit mais avec une Note ajoute une remarque en italique à la rubrique.
- Prix : 4,50 · 4.5 · 4,50 € · +0,50 · gratuit · offert · [PRIX] (à compléter) · vide (= pas de prix affiché).

Sécurité : seule une adresse Google Sheets en https est acceptée ; tout le texte est
échappé (aucun HTML n'est interprété) ; tailles limitées. En cas de problème,
le script s'arrête avec une erreur et la page en ligne n'est pas modifiée.
"""
import csv, html, io, re, sys, unicodedata, urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
GABARIT = RACINE / 'outils' / 'tarifs-gabarit.html'
SORTIE = RACINE / 'site' / 'tarifs-9ac437.html'
COLONNES = ['Rubrique', 'Sous-rubrique', 'Produit', 'Prix', 'Note']
MAX_OCTETS, MAX_LIGNES, MAX_CAR = 200_000, 300, 120
PRIX_OK = re.compile(r'^(\+)?\s*(\d{1,3})(?:[.,](\d{1,2}))?\s*(?:€|eur|euros?)?$', re.I)
MOTS_OK = {'gratuit': 'gratuit', 'offert': 'offert', '[prix]': '[PRIX]'}

# Styles des cartes, dans l'ordre des rubriques (puis on recommence)
STYLES = [
    ('background: #FFE7C2', '#16213E', '#8A6A45', '#4A5470', '#7A5C38'),
    ('background: #FFE7C2', '#16213E', '#8A6A45', '#4A5470', '#7A5C38'),
    ('background: #FFFFFF; border: 1.5px solid #EBDCC6', '#16213E', '#B8936B', '#4A5470', '#7A5C38'),
    ('background: #16213E', '#FBF3E6', '#B8936B', '#D5DAE6', '#D9B78F'),
]


def erreur(msg):
    print(f'::error::{msg}')
    sys.exit(1)


def avertir(msg):
    print(f'::warning::{msg}')


def lire(source):
    if re.match(r'^https?://', source):
        if not source.startswith('https://docs.google.com/spreadsheets/'):
            erreur("Adresse refusée : seul un Google Sheet publié (https://docs.google.com/spreadsheets/...) est accepté.")
        req = urllib.request.Request(source, headers={'User-Agent': 'omiam-tarifs'})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if 'text/csv' not in r.headers.get('Content-Type', ''):
                    erreur('Le lien ne renvoie pas un CSV : vérifier « Publier sur le web › format CSV ».')
                brut = r.read(MAX_OCTETS + 1)
        except OSError as e:
            erreur(f'Google Sheets injoignable ({e}) : la page en ligne est conservée.')
    else:
        brut = Path(source).read_bytes()
    if len(brut) > MAX_OCTETS:
        erreur('Tableau trop volumineux.')
    return brut.decode('utf-8-sig')


def prix_propre(p, ligne):
    p = p.strip()
    if not p:
        return ''
    if p.lower() in MOTS_OK:
        return MOTS_OK[p.lower()]
    m = PRIX_OK.match(p)
    if not m:
        avertir(f'Ligne {ligne} : prix « {p} » non reconnu, ligne ignorée.')
        return None
    signe, euros, cents = m.group(1) or '', m.group(2), (m.group(3) or '0').ljust(2, '0')
    return f'{signe}{int(euros)},{cents} €'


def ancre(txt):
    t = unicodedata.normalize('NFKD', txt).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-') or 'rubrique'


def lignes_valides(texte):
    lecteur = csv.reader(io.StringIO(texte))
    entete = [c.strip() for c in next(lecteur, [])]
    if entete[:5] != COLONNES:
        erreur(f'Colonnes attendues : {", ".join(COLONNES)} (trouvé : {", ".join(entete)}).')
    rubriques = {}
    for n, row in enumerate(lecteur, start=2):
        if n > MAX_LIGNES + 1:
            erreur(f'Plus de {MAX_LIGNES} lignes : tableau refusé.')
        row = [c.strip() for c in row] + [''] * 5
        rub, sous, prod, prix, note = row[:5]
        if not any((rub, sous, prod, prix, note)):
            continue
        if any(len(c) > MAX_CAR for c in (rub, sous, prod, prix, note)):
            avertir(f'Ligne {n} : texte trop long (plus de {MAX_CAR} caractères), ligne ignorée.')
            continue
        if not rub:
            avertir(f'Ligne {n} : rubrique vide, ligne ignorée.')
            continue
        groupes = rubriques.setdefault(rub, {})
        bloc = groupes.setdefault(sous, {'items': [], 'notes': []})
        if prod:
            p = prix_propre(prix, n)
            if p is None:
                continue
            bloc['items'].append((prod, p))
        elif note:
            bloc['notes'].append(note)
    if not any(b['items'] for g in rubriques.values() for b in g.values()):
        erreur('Aucun produit valide dans le tableau : la page en ligne est conservée.')
    return rubriques


def rendre(rubriques):
    e = html.escape
    nav, cartes, vues = [], [], set()
    for i, (rub, groupes) in enumerate(rubriques.items()):
        fond, texte, pointilles, note_c, sous_c = STYLES[i % len(STYLES)]
        a = ancre(rub)
        while a in vues:
            a += '-2'
        vues.add(a)
        nav.append(f'<a href="#{a}" style="padding: 12px 18px; border-radius: 999px; background: #FFE7C2; '
                   f'color: #16213E; text-decoration: none; font-weight: 700">{e(rub)}</a>')
        h = [f'<section id="{a}" style="{fond}; color: {texte}; border-radius: 24px; padding: 28px; '
             f'display: flex; flex-direction: column; gap: 12px">',
             f'<h2 style="margin: 0 0 6px; font-size: 24px; letter-spacing: 2px; text-transform: uppercase">{e(rub)}</h2>']
        premier = True
        for sous, bloc in groupes.items():
            if sous:
                marge = '4px' if premier else '12px'
                h.append(f'<h3 style="margin: {marge} 0 2px; font-size: 18px; letter-spacing: 1px; color: {sous_c}">{e(sous)}</h3>')
            for prod, p in bloc['items']:
                if p:
                    h.append(f'<div style="display: flex; align-items: baseline; gap: 8px; font-size: 16px">'
                             f'<span style="font-weight: 600">{e(prod)}</span>'
                             f'<span style="flex: 1; border-bottom: 1.5px dotted {pointilles}"></span>'
                             f'<span style="font-weight: 700; white-space: nowrap">{e(p)}</span></div>')
                else:
                    h.append(f'<div style="font-size: 16px"><span style="font-weight: 600">{e(prod)}</span></div>')
            for note in bloc['notes']:
                h.append(f'<p style="margin: 0; font-size: 14px; font-style: italic; color: {note_c}">{e(note)}</p>')
            premier = False
        h.append('</section>')
        cartes.append('\n'.join(h))
    nav_html = ('<nav aria-label="Rubriques des tarifs" style="display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px">\n'
                + '\n'.join(nav) + '\n</nav>')
    grille = ('<div style="max-width: 1200px; margin: 0 auto; padding: 48px 24px 72px; display: grid; '
              'grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 24px; align-items: start">\n'
              + '\n'.join(cartes) + '\n</div>')
    return nav_html, grille


def main():
    if len(sys.argv) != 2:
        erreur('Usage : generer_tarifs.py <fichier.csv | lien CSV Google Sheets>')
    nav, grille = rendre(lignes_valides(lire(sys.argv[1])))
    gabarit = GABARIT.read_text(encoding='utf-8')
    if gabarit.count('<!--NAV-->') != 1 or gabarit.count('<!--TARIFS-->') != 1:
        erreur('Gabarit de page abîmé (repères NAV/TARIFS).')
    page = gabarit.replace('<!--NAV-->', nav).replace('<!--TARIFS-->', grille)
    ancienne = SORTIE.read_text(encoding='utf-8') if SORTIE.exists() else ''
    if page == ancienne:
        print('Aucun changement de tarifs.')
        return
    SORTIE.write_text(page, encoding='utf-8')
    print(f'Page des prix mise à jour : {SORTIE.relative_to(RACINE)}')


if __name__ == '__main__':
    main()
