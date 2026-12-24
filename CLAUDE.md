# O'miam — site vitrine (consignes)

Site vitrine de la boutique **O'miam – Sucré & Salé**, 4 rue Gambetta, 53200 Château-Gontier-sur-Mayenne.
Conçu et maintenu par Bruno Jousseaume avec Claude, à partir d'une maquette sur un canevas Claude Design.

## Organisation
- `site/` : le site publié tel quel (HTML statique, aucune compilation). C'est le seul dossier servi.
- Pages publiques : `index.html` (accueil), `carte.html` (la carte, **sans aucun prix**), `infos.html`.
- Dans `carte.html`, la section « Toute la carte » (entre `<!--CARTE-DEBUT-->` et `<!--CARTE-FIN-->`) est **générée** depuis le Google Sheet par `outils/generer_tarifs.py`, **sans prix** (les remarques contenant un chiffre, « € » ou « euro » sont écartées). Ne pas la modifier à la main ; le reste de la page (photos, textes) reste écrit à la main.
- Page des prix : `tarifs-9ac437.html`, ouverte **uniquement** par le QR code des tables. Elle n'est liée depuis aucune page, reste toujours en `noindex` et n'entre jamais dans un sitemap. Ne jamais afficher de prix ailleurs sur le site. Si son nom change, il faut régénérer et réimprimer le QR code.
- Le menu et le pied de page sont recopiés dans chaque page : toute modification doit être faite dans les 4.
- **La page des prix est générée**, ne jamais la modifier à la main : la source est le Google Sheet du commerçant (lien dans la variable GitHub `TARIFS_CSV_URL`). `outils/generer_tarifs.py` la fabrique à partir du gabarit `outils/tarifs-gabarit.html` ; la tâche `.github/workflows/tarifs.yml` vérifie le tableau **une fois par jour, vers 6 h 13 (hiver) / 7 h 13 (été)** et envoie la page si un prix a changé. Règle convenue : les changements de prix se font la veille au soir. Pour changer la mise en page de cette page, modifier le gabarit ou le générateur. `donnees/tarifs.csv` n'est que le modèle de départ du tableau.

## Carte PDF par e-mail
- La même carte est publiée sur le site à l'adresse **`/tarifs-9ac437.pdf`** : **nom FIXE, à ne jamais renommer** (Bruno l'utilise en favori). Chaque nouvelle version remplace la précédente (même commit que la page des prix). Aucun lien vers ce fichier ; `noindex` permanent via `_headers` / `.htaccess`, même après l'ouverture officielle.
- À chaque changement de prix, la tâche `tarifs.yml` met à jour `donnees/tarifs-en-ligne.json` (état publié, sert au calcul des changements), fabrique la carte A4 (`outils/carte_pdf.py`, Chrome sans fenêtre) et l'envoie par Gmail (`outils/envoyer_carte.py`) avec le résumé des changements.
- Identifiants d'envoi uniquement dans les **Secrets** GitHub `MAIL_USER` / `MAIL_APP_PASSWORD` (mot de passe d'application Google) ; destinataires dans la variable `MAIL_TO`. Ne jamais afficher ces valeurs dans un journal.

## Statistiques
- Compteur maison : `site/stats.js` (sur les 4 pages, à garder sur toute nouvelle page) → fonction `netlify/functions/vue.mjs` (`/api/vue`) → Netlify Blobs (store `statistiques`). Aucune IP, aucun cookie, « Do Not Track » respecté, robots ignorés, conservation 13 mois.
- Tableau de bord privé : `netlify/functions/statistiques.mjs` (`/statistiques`), Basic Auth avec les variables Netlify `STATS_USER` / `STATS_PASSWORD` (jamais dans le dépôt ; sans elles, accès fermé).
- Pour distinguer les QR codes : ajouter `?src=table|vitrine|comptoir|tablette|flyer` à l'adresse des futurs QR codes (liste dans `netlify/lib/stats-commun.mjs`).

## Charte graphique
- Bleu nuit `#16213E` (en-têtes, pied de page, blocs forts), pêche `#FFE7C2`, crème `#FEF5EC`, caramel `#B8936B` (décor), caramel foncé `#8A6A45` / `#7A5C38` pour le texte sur fond clair.
- Titres : Marcellus ; texte : Nunito Sans. Polices hébergées dans `site/fonts/`, jamais chargées depuis Google.
- Logo : `images/logo-omiam-clair.png` sur fond bleu nuit, `images/logo-omiam.png` sur fond clair.
- Contraste du texte ≥ 4,5:1 ; cibles cliquables ≥ 44 px ; pages lisibles sur téléphone (la page des prix est lue après un scan, sur téléphone).

## Contenu
- Ne jamais inventer de produit ni de prix : une valeur inconnue reste `[PRIX]` en attendant l'information (dans le tableau, la valeur `[PRIX]` est acceptée).
- Horaires : lundi fermé ; mardi → samedi 9h00–15h00 et 16h00–18h00 ; dimanche 9h00–14h00 (aussi dans `site/jour.js`).
- Pas de téléphone. Instagram : https://www.instagram.com/omiamcg/ (@omiamcg).
- Plan d'accès : capture Google Maps cliquable (mention « Carte © Google »), pas de carte intégrée (RGPD).

## Crédits Netlify (offre gratuite)
- 300 crédits par mois ; **chaque mise en production coûte 15 crédits** (≈ 20 par mois). Regrouper les modifications du site en un seul envoi ; ne pas multiplier les petits commits poussés sur `main`.
- `netlify.toml` (`ignore`) : Netlify ne republie que si `site/`, `netlify/`, `netlify.toml` ou `package*.json` changent ; une modification des outils ou de la documentation ne coûte rien.
- Le dépôt doit rester **public** (compte propriétaire omiam53200) : sur l'offre gratuite, un dépôt privé bloque les mises en ligne (« Unrecognized Git contributor »).

## Sécurité
- Politique de sécurité stricte (`site/_headers` pour Netlify, `site/.htaccess` pour Apache/OVH) : aucun script en ligne, aucune ressource externe. Tout script va dans un fichier `.js` du site.
- Aucun service tiers (polices, cartes, statistiques) sans accord de Bruno : chacun implique des cookies ou l'envoi de l'IP des visiteurs (RGPD).
- Tant que le commerçant n'a pas validé le site : garder `noindex` (balise meta + en-tête X-Robots-Tag). À retirer à la mise en production, en ajoutant alors un sitemap et des mentions légales complètes.
- Ne jamais mettre d'identifiant, mot de passe ou clé dans le dépôt : uniquement dans les secrets GitHub ou les réglages de l'hébergeur.
