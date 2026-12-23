#!/usr/bin/env python3
"""Fabrique la carte imprimable (PDF A4) aux couleurs d'O'miam à partir de donnees/tarifs-en-ligne.json.

Usage : python3 outils/carte_pdf.py <sortie.pdf>
Le rendu PDF utilise Google Chrome / Chromium en mode sans fenêtre (préinstallé sur les machines GitHub).
Variable CHROME facultative : chemin du navigateur à utiliser.
"""
import html, json, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
ETAT = RACINE / 'donnees' / 'tarifs-en-ligne.json'
FONTS = RACINE / 'site' / 'fonts'
LOGO = RACINE / 'site' / 'images' / 'logo-omiam-clair.png'
QR = RACINE / 'outils' / 'assets' / 'qr-carte.png'
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
e = html.escape


def date_fr(d):
    return f'{d.day}{"er" if d.day == 1 else ""} {MOIS[d.month - 1]} {d.year}'


def page_html(etat, quand, compact=False):
    blocs = []
    for r in etat:
        h = [f'<section class="rub"><h2>{e(r["rubrique"])}</h2>']
        for g in r['groupes']:
            if g['sous']:
                h.append(f'<h3>{e(g["sous"])}</h3>')
            for prod, prix in g['items']:
                h.append(f'<div class="ligne"><span class="nom">{e(prod)}</span><span class="pts"></span>'
                         f'<span class="prix">{e(prix)}</span></div>' if prix else
                         f'<div class="ligne"><span class="nom">{e(prod)}</span></div>')
            for n in g['notes']:
                h.append(f'<p class="note">{e(n).replace(" €", "&nbsp;€")}</p>')
        h.append('</section>')
        blocs.append('\n'.join(h))
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>O'miam — Notre carte</title>
<style>
@font-face {{ font-family: 'Marcellus'; src: url('{(FONTS / "marcellus-latin-400-normal.woff2").as_uri()}') format('woff2'); }}
@font-face {{ font-family: 'Nunito Sans'; src: url('{(FONTS / "nunito-sans-latin-wght-normal.woff2").as_uri()}') format('woff2'); font-weight: 200 1000; }}
@font-face {{ font-family: 'Nunito Sans'; font-style: italic; src: url('{(FONTS / "nunito-sans-latin-wght-italic.woff2").as_uri()}') format('woff2'); font-weight: 200 1000; }}
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; background: #FEF5EC; color: #16213E; font-family: 'Nunito Sans', sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.feuille {{ min-height: 296.5mm; display: flex; flex-direction: column; }}
.corps {{ flex: 1; }}
.tete {{ background: #16213E; color: #FBF3E6; padding: 7mm 14mm 6mm; display: flex; align-items: center; justify-content: space-between; }}
.tete img {{ height: 26mm; }}
.titre {{ text-align: right; }}
.titre h1 {{ font-family: 'Marcellus', serif; font-weight: 400; font-size: 34pt; margin: 0; letter-spacing: 1pt; }}
.titre p {{ margin: 2mm 0 0; color: #D9B78F; font-size: 10.5pt; letter-spacing: 3pt; text-transform: uppercase; font-weight: 700; }}
.corps {{ padding: 7mm 14mm 3mm; columns: 3; column-gap: 7mm; column-fill: balance; }}
.rub {{ margin: 0 0 4.5mm; }}
h2, h3 {{ break-after: avoid; }}
.ligne, .note {{ break-inside: avoid; }}
h2 {{ font-family: 'Marcellus', serif; font-weight: 400; font-size: 13pt; letter-spacing: 1.5pt; text-transform: uppercase; margin: 0 0 3mm;
      padding-bottom: 1.5mm; border-bottom: 1.2pt solid #B8936B; }}
h3 {{ font-size: 9.5pt; color: #7A5C38; margin: 3mm 0 1.2mm; letter-spacing: .5pt; }}
.ligne {{ display: flex; align-items: baseline; gap: 1.5mm; font-size: 9pt; margin: 0.7mm 0; }}
.nom {{ font-weight: 600; }}
.pts {{ flex: 1; border-bottom: 1pt dotted #B8936B; transform: translateY(-1mm); }}
.prix {{ font-weight: 700; white-space: nowrap; }}
.note {{ font-size: 8pt; font-style: italic; color: #4A5470; margin: 1mm 0 0; }}
.pied {{ margin: 0 14mm 9mm; padding: 4mm 5mm; background: #FFE7C2; border-radius: 4mm; display: flex; align-items: center; gap: 5mm; break-inside: avoid; }}
.pied img {{ width: 24mm; height: 24mm; background: #fff; border-radius: 2mm; }}
.pied div {{ font-size: 9.5pt; line-height: 1.5; }}
.pied strong {{ font-family: 'Marcellus', serif; font-weight: 400; font-size: 12pt; }}
</style></head><body><div class="feuille">
<div class="tete"><img src="{LOGO.as_uri()}" alt="O'miam"><div class="titre"><h1>Notre carte</h1><p>Sucré &amp; salé · simplement gourmand</p></div></div>
<main class="corps">
{chr(10).join(blocs)}
</main>
{PIED_COMPACT if compact else f"""<div class="pied"><img src="{QR.as_uri()}" alt="QR code"><div><strong>O'miam — Sucré &amp; Salé</strong><br>
4 rue Gambetta, 53200 Château-Gontier-sur-Mayenne · Instagram @omiamcg<br>
Mardi → samedi 9 h – 15 h et 16 h – 18 h · dimanche 9 h – 14 h · fermé le lundi<br>
<span style="color:#7A5C38">Carte du {e(date_fr(quand))} · scannez le QR code pour la carte en ligne</span></div></div>"""}
</div></body></html>'''


# Pied de page réduit (une ligne dans un encadré), utilisé si la carte ne tient pas sur une page avec le bandeau complet
PIED_COMPACT = ('<div class="pied" style="justify-content:center;padding:2.5mm 5mm;margin-bottom:7mm">'
                "<strong>O'miam — Sucré &amp; Salé</strong></div>")


def nb_pages(pdf):
    return len(re.findall(rb'/Type\s*/Page[^s]', pdf.read_bytes()))


def navigateur():
    for c in [os.environ.get('CHROME'), 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser']:
        if c and (shutil.which(c) or Path(c).exists()):
            return shutil.which(c) or c
    print('::error::Chrome/Chromium introuvable pour fabriquer le PDF.'); sys.exit(1)


def main():
    if len(sys.argv) != 2:
        print('Usage : carte_pdf.py <sortie.pdf>'); sys.exit(1)
    sortie = Path(sys.argv[1]).resolve()
    etat = json.loads(ETAT.read_text(encoding='utf-8'))
    quand = datetime.now(ZoneInfo('Europe/Paris'))
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'carte.html'
        for compact in (False, True):
            src.write_text(page_html(etat, quand, compact), encoding='utf-8')
            subprocess.run([navigateur(), '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                            '--allow-file-access-from-files', f'--print-to-pdf={sortie}', src.as_uri()],
                           check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if nb_pages(sortie) <= 1:
                break
            if not compact:
                print('Carte trop longue pour une page : pied de page réduit (sans QR code).')
    if not sortie.exists() or sortie.stat().st_size < 1000:
        print('::error::Le PDF de la carte n\'a pas été créé.'); sys.exit(1)
    print(f'Carte PDF créée : {sortie} ({nb_pages(sortie)} page(s), {sortie.stat().st_size // 1024} Ko)')


if __name__ == '__main__':
    main()
