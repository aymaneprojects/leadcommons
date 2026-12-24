# Mémoire de Malo

- Constat du 24/12/2026 : à 390 px, la barre latérale occupait 600 px de haut avant le contenu et les pages débordaient de 72 px.
- Corrigé le 24/12/2026 : sous 820 px la barre latérale est un tiroir (`navOpen` dans `app.js`, `:target` sans JS), l'aide passe en fin de page, les filtres sont fermés par défaut.
- Pièges de débordement : une grille sans `grid-template-columns: minmax(0, 1fr)` grandit avec son contenu ; un `.sr-only` dans un tableau défilant élargit la page si `.table-wrap` n'est pas en `position: relative`.
- `engage.css`, `pipeline.css` et `tools.css` se chargent après `shell.css` : à spécificité égale, ce sont eux qui gagnent.
- Icônes : `icon()` lit `sprite.svg`, `tic()` lit `tools-sprite.svg` ; un nom absent s'affiche vide, sans erreur.
- Navigation (24/12/2026) : `feedback.js` échange `#main` et `#page-dialogs`, le menu et la barre du haut restent. Un script de page doit écouter `lc:page` (ou être délégué sur `document`), sinon ajouter sa page à `plain()`. Mesuré en local, machine chargée : clic → affichage, médiane 102 ms contre environ 200 ms avant.
- `@view-transition` natif essayé puis retiré : 100 à 250 ms de plus par page en Chromium sans GPU.
- Un nom de liste long élargit les `select` : tester avec des données longues.
