# O'miam — Sucré & Salé

Site vitrine de la boutique O'miam (Château-Gontier-sur-Mayenne) : accueil, carte et infos pratiques.
Les prix sont sur une page à part (`site/tarifs-9ac437.html`), accessible uniquement par le QR code posé sur les tables.

## Publier avec Netlify
1. Sur app.netlify.com : **Add new project › Import an existing project › GitHub**, puis choisir `omiam53200/omiam`.
2. Netlify lit `netlify.toml` : rien à compiler, le dossier publié est `site/`. Cliquer sur **Deploy**.
3. Ensuite, chaque modification envoyée sur la branche `main` est mise en ligne automatiquement.

## Faire une modification
Les modifications sont préparées avec Claude (maquette + génération des pages), puis envoyées dans ce dépôt.
L'historique GitHub permet de revenir à n'importe quelle version précédente.

## Avant la mise en ligne définitive
- Retirer le `noindex` (balise meta des 4 pages + `X-Robots-Tag` dans `site/_headers` et `site/.htaccess`).
- Brancher le nom de domaine d'O'miam sur l'hébergeur.
- Ajouter les mentions légales (obligatoires pour un site professionnel).
- Générer le QR code définitif vers `/tarifs-9ac437.html` sur le nouveau domaine (garder la page en `noindex`).
