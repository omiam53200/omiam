# O'miam — Sucré & Salé

Site vitrine de la boutique O'miam (Château-Gontier-sur-Mayenne) : accueil, carte et infos pratiques.
Les prix sont sur une page à part (`site/tarifs-9ac437.html`), accessible uniquement par le QR code posé sur les tables.

## Publier avec Netlify
1. Sur app.netlify.com : **Add new project › Import an existing project › GitHub**, puis choisir `omiam53200/omiam`.
2. Netlify lit `netlify.toml` : rien à compiler, le dossier publié est `site/`. Cliquer sur **Deploy**.
3. Ensuite, chaque modification envoyée sur la branche `main` est mise en ligne automatiquement.

## Mettre à jour les prix (Google Sheets)
1. Importer `donnees/tarifs.csv` dans un Google Sheet (Fichier › Importer › Importer › Remplacer la feuille).
2. Ne pas renommer ni déplacer les 5 colonnes : Rubrique, Sous-rubrique, Produit, Prix, Note.
   - Prix : `4,50`, `4,50 €`, `+0,50`, `gratuit`, `offert`, `[PRIX]` ou vide.
   - Une ligne avec seulement une Note ajoute une remarque en italique.
   - L'ordre des lignes est l'ordre d'affichage.
3. Fichier › Partager › Publier sur le web : la feuille, format **CSV** › Publier, puis copier le lien.
4. Dans GitHub : Settings › Secrets and variables › Actions › onglet **Variables** › New repository variable
   `TARIFS_CSV_URL` = le lien copié.
5. C'est tout : chaque matin vers 6 h 13 (hiver) / 7 h 13 (été), les changements sont repris et mis en ligne.
   **Règle : modifier les prix la veille au soir.** Erreur urgente : onglet Actions › « Tarifs depuis Google Sheets » › Run workflow
   (chaque mise en ligne coûte 15 des 300 crédits Netlify mensuels).

Si le tableau est mal rempli (colonnes changées, aucun produit valide) ou si Google ne répond pas,
la page en ligne n'est pas modifiée et une erreur apparaît dans l'onglet Actions.

## Carte PDF envoyée par e-mail
À chaque changement de tarifs (le matin), la tâche GitHub fabrique une carte A4 aux couleurs d'O'miam
(`outils/carte_pdf.py`) et l'envoie par Gmail avec le résumé des changements (`outils/envoyer_carte.py`).
Réglages (GitHub › Settings › Secrets and variables › Actions) :
- onglet **Secrets** (chiffrés) : `MAIL_USER` = adresse Gmail expéditrice, `MAIL_APP_PASSWORD` = mot de passe
  d'application Google (validation en deux étapes requise) ;
- onglet **Variables** (facultatif) : `MAIL_TO` = destinataire(s), séparés par des virgules (par défaut : `MAIL_USER`).
Essai : Actions › « Tarifs depuis Google Sheets » › Run workflow › cocher « Envoyer quand même la carte actuelle ».

## Statistiques de visite (privées)
Compteur maison, sans cookie ni adresse IP : chaque page envoie seulement son nom à `/api/vue`
(fonction Netlify), les visites sont stockées dans Netlify Blobs, regroupées par jour et conservées 13 mois.

Tableau de bord : **https://omiam.netlify.app/statistiques** (identifiant + mot de passe).
L'identifiant et le mot de passe ne sont **jamais** dans ce dépôt : les saisir dans Netlify,
projet omiam › Project configuration › Environment variables › Add a variable :
- `STATS_USER` = l'identifiant ;
- `STATS_PASSWORD` = le mot de passe (cocher « Contains secret values », portée **Functions**).
Puis Deploys › Trigger deploy › Deploy project pour qu'ils soient pris en compte.
Sans ces deux variables, le tableau de bord reste fermé.

## Faire une modification
Les modifications sont préparées avec Claude (maquette + génération des pages), puis envoyées dans ce dépôt.
L'historique GitHub permet de revenir à n'importe quelle version précédente.

## Avant la mise en ligne définitive
- Retirer le `noindex` (balise meta des 4 pages + `X-Robots-Tag` dans `site/_headers` et `site/.htaccess`).
- Brancher le nom de domaine d'O'miam sur l'hébergeur.
- Ajouter les mentions légales (obligatoires pour un site professionnel).
- Générer le QR code définitif vers `/tarifs-9ac437.html` sur le nouveau domaine (garder la page en `noindex`).
