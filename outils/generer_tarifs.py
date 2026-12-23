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
import csv, html, io, json, os, re, sys, unicodedata, urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
GABARIT = RACINE / 'outils' / 'tarifs-gabarit.html'
SORTIE = RACINE / 'site' / 'tarifs-9ac437.html'
CARTE = RACINE / 'site' / 'carte.html'             # page publique « La carte » : liste SANS prix, entre les repères
ETAT = RACINE / 'donnees' / 'tarifs-en-ligne.json'   # derniers tarifs publiés (sert à repérer les changements)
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
        # Lien « page web » (pubhtml) au lieu du lien CSV : on le convertit
        m = re.match(r'^(https://docs\.google\.com/spreadsheets/d/e/[A-Za-z0-9_-]+)/pubhtml(?:\?(.*))?$', source)
        if m:
            params = [x for x in (m.group(2) or '').split('&') if x and not x.startswith('output=')]
            source = m.group(1) + '/pub?' + '&'.join(params + ['output=csv'])
            avertir('Lien « page web » converti en lien CSV (pensez à corriger TARIFS_CSV_URL).')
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


def etat(rubriques):
    return [{'rubrique': r, 'groupes': [{'sous': s, 'items': b['items'], 'notes': b['notes']} for s, b in g.items()]}
            for r, g in rubriques.items()]


def a_plat(et):
    return {(r['rubrique'], g['sous'], p): prix for r in et for g in r['groupes'] for p, prix in g['items']}


def changements(ancien, nouveau):
    a, n = a_plat(ancien), a_plat(nouveau)
    nom = lambda k: k[2] + (f' ({k[1]})' if k[1] else '') + f' — {k[0]}'
    return {
        'modifies': [[nom(k), a[k] or '—', n[k] or '—'] for k in n if k in a and a[k] != n[k]],
        'ajoutes': [[nom(k), n[k] or '—'] for k in n if k not in a],
        'retires': [[nom(k), a[k] or '—'] for k in a if k not in n],
        'autres': json.dumps([[r['rubrique'], [g['notes'] for g in r['groupes']]] for r in ancien], ensure_ascii=False)
                  != json.dumps([[r['rubrique'], [g['notes'] for g in r['groupes']]] for r in nouveau], ensure_ascii=False)
                  or [r['rubrique'] for r in ancien] != [r['rubrique'] for r in nouveau],
    }


PRIX_DANS_TEXTE = re.compile(r'\d|€|euro', re.I)   # une remarque qui parle de prix n'apparaît pas sur le site public


def rendre_carte(rubriques):
    """Section « Toute la carte » de la page publique : produits, sous-rubriques et remarques, sans AUCUN prix."""
    e = html.escape
    cartes = []
    for i, (rub, groupes) in enumerate(rubriques.items()):
        h = [f'<div style="background: {"#FFE7C2" if i % 2 == 0 else "#FEF5EC"}; color: #16213E; border-radius: 24px; padding: 26px; '
             f'display: flex; flex-direction: column; gap: 8px; break-inside: avoid">',
             f'<h3 style="margin: 0 0 4px; font-size: 22px; letter-spacing: 1.5px; text-transform: uppercase; '
             f'border-bottom: 1.5px solid #B8936B; padding-bottom: 8px">{e(rub)}</h3>']
        contenu = False
        for sous, bloc in groupes.items():
            notes = [n for n in bloc['notes'] if not PRIX_DANS_TEXTE.search(n)]
            if not bloc['items'] and not notes:
                continue
            if sous:
                h.append(f'<h4 style="margin: 8px 0 0; font-size: 17px; color: #7A5C38; letter-spacing: .5px">{e(sous)}</h4>')
            if bloc['items']:
                h.append('<ul style="margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 3px; font-size: 16px; line-height: 1.45">'
                         + ''.join(f'<li>{e(prod)}</li>' for prod, _ in bloc['items']) + '</ul>')
            for n in notes:
                h.append(f'<p style="margin: 0; font-size: 14px; font-style: italic; color: #4A5470">{e(n)}</p>')
            contenu = True
        h.append('</div>')
        if contenu:
            cartes.append('\n'.join(h))
    return ('<!--CARTE-DEBUT-->\n<!-- Section générée automatiquement depuis le Google Sheet (outils/generer_tarifs.py) : ne pas modifier à la main. -->\n'
            '<section id="toute-la-carte" style="background: #16213E; color: #FBF3E6">\n'
            '<div style="max-width: 1200px; margin: 0 auto; padding: 72px 32px; display: flex; flex-direction: column; gap: 32px">\n'
            '<div style="display: flex; flex-direction: column; gap: 10px">\n'
            '<span style="font-size: 14px; font-weight: 700; letter-spacing: 4px; text-transform: uppercase; color: #D9B78F">Toute la carte</span>\n'
            '<h2 style="margin: 0; font-size: 46px; letter-spacing: 1px">Tous nos produits</h2>\n'
            '<p style="margin: 0; font-size: 17px; color: #D5DAE6">Les prix sont affichés en boutique : scannez le QR code sur votre table.</p>\n</div>\n'
            '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; align-items: start">\n'
            + '\n'.join(cartes) + '\n</div>\n</div>\n</section>\n<!--CARTE-FIN-->')


def main():
    if len(sys.argv) != 2:
        erreur('Usage : generer_tarifs.py <fichier.csv | lien CSV Google Sheets>')
    rubriques = lignes_valides(lire(sys.argv[1]))
    nouvel_etat = json.loads(json.dumps(etat(rubriques), ensure_ascii=False))  # mêmes types que le fichier relu
    ancien_etat = json.loads(ETAT.read_text(encoding='utf-8')) if ETAT.exists() else None
    nav, grille = rendre(rubriques)
    gabarit = GABARIT.read_text(encoding='utf-8')
    if gabarit.count('<!--NAV-->') != 1 or gabarit.count('<!--TARIFS-->') != 1:
        erreur('Gabarit de page abîmé (repères NAV/TARIFS).')
    page = gabarit.replace('<!--NAV-->', nav).replace('<!--TARIFS-->', grille)
    ancienne = SORTIE.read_text(encoding='utf-8') if SORTIE.exists() else ''
    carte_ancienne = CARTE.read_text(encoding='utf-8')
    debut, fin = carte_ancienne.find('<!--CARTE-DEBUT-->'), carte_ancienne.find('<!--CARTE-FIN-->')
    if debut < 0 or fin < debut:
        erreur('Repères CARTE-DEBUT / CARTE-FIN absents de site/carte.html.')
    carte = carte_ancienne[:debut] + rendre_carte(rubriques) + carte_ancienne[fin + len('<!--CARTE-FIN-->'):]
    if page == ancienne and ancien_etat == nouvel_etat and carte == carte_ancienne:
        print('Aucun changement de tarifs.')
        return
    SORTIE.write_text(page, encoding='utf-8')
    CARTE.write_text(carte, encoding='utf-8')
    ETAT.write_text(json.dumps(nouvel_etat, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # Résumé des changements pour l'e-mail (chemin fourni par la tâche GitHub)
    if os.environ.get('OMIAM_CHANGEMENTS') and ancien_etat is not None:
        Path(os.environ['OMIAM_CHANGEMENTS']).write_text(
            json.dumps(changements(ancien_etat, nouvel_etat), ensure_ascii=False), encoding='utf-8')
    print(f'Page des prix mise à jour : {SORTIE.relative_to(RACINE)}')


if __name__ == '__main__':
    main()
