#!/usr/bin/env python3
"""Envoie par e-mail (Gmail) la carte PDF et le résumé des changements de prix.

Usage : python3 outils/envoyer_carte.py <carte.pdf> <changements.json>
Variables d'environnement (Secrets / Variables GitHub, jamais dans le dépôt) :
  MAIL_USER          adresse Gmail expéditrice                       (secret)
  MAIL_APP_PASSWORD  « mot de passe d'application » Google (16 lettres) (secret)
  MAIL_TO            destinataire(s), séparés par des virgules ; par défaut MAIL_USER
"""
import html, json, os, re, smtplib, ssl, sys
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

ADRESSE = re.compile(r'^[^@\s,;<>]+@[^@\s,;<>]+\.[a-z]{2,}$', re.I)


def main():
    if len(sys.argv) != 3:
        print('Usage : envoyer_carte.py <carte.pdf> <changements.json>'); sys.exit(1)
    user, mdp = os.environ.get('MAIL_USER', '').strip(), os.environ.get('MAIL_APP_PASSWORD', '').replace(' ', '')
    if not user or not mdp:
        print('::notice title=E-mail::Envoi non configuré (secrets MAIL_USER / MAIL_APP_PASSWORD absents) : carte non envoyée.')
        return
    dest = [a.strip() for a in (os.environ.get('MAIL_TO') or user).split(',') if a.strip()]
    if not dest or not all(ADRESSE.match(a) for a in [user] + dest) or len(dest) > 5:
        print('::error::Adresse e-mail invalide dans MAIL_USER ou MAIL_TO.'); sys.exit(1)
    pdf = Path(sys.argv[1]); ch = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    jour = datetime.now(ZoneInfo('Europe/Paris')).strftime('%d/%m/%Y')

    # Résumé des changements, en texte et en HTML (tout le texte du tableau est échappé)
    t, h = [], []
    def section(titre, lignes, fmt):
        if lignes:
            t.append(titre); h.append(f'<h3 style="color:#16213E;margin:18px 0 6px">{html.escape(titre)}</h3><ul style="margin:0;padding-left:20px">')
            for l in lignes:
                t.append('  • ' + fmt(l, False)); h.append('<li style="margin:3px 0">' + fmt(l, True) + '</li>')
            h.append('</ul>')
    E = lambda x, esc: html.escape(x) if esc else x
    section('Prix modifiés', ch.get('modifies', []), lambda l, esc: f'{E(l[0], esc)} : {E(l[1], esc)} → ' + (f'<strong>{E(l[2], esc)}</strong>' if esc else l[2]))
    section('Produits ajoutés', ch.get('ajoutes', []), lambda l, esc: f'{E(l[0], esc)} : {E(l[1], esc)}')
    section('Produits retirés', ch.get('retires', []), lambda l, esc: E(l[0], esc))
    if ch.get('autres'):
        t.append('Autres modifications : remarques ou ordre des rubriques.')
        h.append('<p>Autres modifications : remarques ou ordre des rubriques.</p>')
    if not t:
        t.append('Mise à jour de la carte (aucun prix modifié).'); h.append('<p>Mise à jour de la carte (aucun prix modifié).</p>')

    msg = EmailMessage()
    if ch.get('essai'):
        t, h = ['Envoi de test : voici la carte actuelle.'], ['<p><strong>Envoi de test</strong> : voici la carte actuelle.</p>']
    msg['Subject'] = f"O'miam — carte {'actuelle (envoi de test)' if ch.get('essai') else 'mise à jour'} le {jour}"
    msg['From'] = f"Site O'miam <{user}>"
    msg['To'] = ', '.join(dest)
    msg.set_content("Bonjour,\n\nLa carte du site O'miam a été mise à jour.\n\n" + '\n'.join(t) +
                    "\n\nLa carte complète, prête à imprimer, est en pièce jointe (PDF A4).\n\n— Message automatique du site O'miam")
    msg.add_alternative(f'''<div style="font-family:Arial,sans-serif;color:#16213E;max-width:620px">
<div style="background:#16213E;color:#FBF3E6;padding:16px 20px;border-radius:10px 10px 0 0"><strong style="font-size:20px">O'miam — Notre carte</strong><br>
<span style="color:#D9B78F;font-size:13px">Mise à jour du {jour}</span></div>
<div style="background:#FEF5EC;padding:16px 20px;border-radius:0 0 10px 10px">
<p>Bonjour,</p><p>La carte du site O'miam a été mise à jour.</p>{''.join(h)}
<p style="margin-top:18px">La carte complète, <strong>prête à imprimer</strong>, est en pièce jointe (PDF A4).</p>
<p style="color:#7A5C38;font-size:12px">Message automatique du site O'miam.</p></div></div>''', subtype='html')
    msg.add_attachment(pdf.read_bytes(), maintype='application', subtype='pdf',
                       filename=f"Carte O'miam {datetime.now(ZoneInfo('Europe/Paris')).strftime('%Y-%m-%d')}.pdf")

    if os.environ.get('OMIAM_ESSAI'):  # mode test : on écrit le message au lieu de l'envoyer
        Path(os.environ['OMIAM_ESSAI']).write_bytes(bytes(msg)); print('Message écrit (essai).'); return
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ssl.create_default_context(), timeout=30) as s:
            s.login(user, mdp); s.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        print('::error::Gmail refuse la connexion : vérifier MAIL_USER et le mot de passe d\'application (validation en deux étapes requise).'); sys.exit(1)
    print(f'::notice title=E-mail::Carte envoyée à {len(dest)} destinataire(s).')


if __name__ == '__main__':
    main()
