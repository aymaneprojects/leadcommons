# Mémoire de Inès

- Marque : orange `#FF6B1A`, fond `#121110`, titres Space Grotesk, texte Inter. Jetons dans `static/css/app.css`.
- Le logo est la pépite à facettes : `docs/brand/pepite-mark.svg` et `static/icons/pepite.svg`.
- 24/12/2026 : `/welcome` (et `/` en démo). Trois photos validées, trois idées : la roche aux éclats
  d'or (la pépite), les fenêtres allumées (les entreprises), l'établi (ceux qui vendent seuls).
- Captures produit : `tools/welcome_shots/` (données inventées). À refaire quand l'interface change.
- unsplash.com refuse curl (anti-robot) mais répond à WebFetch ; `images.unsplash.com` répond à curl.
  La page de chaque photo dit « Free to use under the Unsplash License » : la vérifier une par une.
- `docs/` n'est pas déployé sur Vercel : une image de page doit vivre dans `static/img/`.
- `.solo` (connexion, opposition, désinscription) : la photo est un `::before`, non chargée sur mobile.
