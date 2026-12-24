# Mémoire de Tomás

- Base du 24/12/2026 : 1849 tests passent, 2 ignorés, environ 3 minutes.
- 24/12/2026 : le lent venait des entreprises enregistrées relues une par une (18 s → 2,4 s pour créer une
  liste après 1 000 entreprises enregistrées). Tester toujours avec beaucoup d'enregistrés, pas une base vide.
- Les exports CSV commencent par un BOM et utilisent `;` en français : décoder en `utf-8-sig` dans les tests.
- La base française du 05/12/2026 n'a que des libellés de section : « restaurants » n'y trouve que les noms
  (75 à Lyon). Normal tant que le pack n'est pas reconstruit avec `packs/naf.csv`.
- Non gérés : départements, codes postaux ; presque aucune entreprise française n'a de domaine, donc
  « ne plus contacter » leur est refusé.
