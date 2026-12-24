# Mémoire de Astrid

- Le plus gros manque : environ 1,3 % des entreprises ont un site web (`docs/dev/data-roadmap.md`).
- SEC EDGAR répond 403 : il faut une adresse de contact joignable, que seul le fondateur peut fournir.
- Logos (24/12/2026) : `insights/fetch.py`, table `company_logos`. Essai réel sur 14 entreprises du pack
  d'exemple : 7 logos ; 5 des 7 autres sites sont illisibles par le robot (0 page).
- Piège : certains sites répondent 406 à `Accept: text/html` sur robots.txt et les images (50hertz.com).
- Donnée fausse à corriger : 3Com a pour domaine `archive.org` dans le pack d'exemple.
- Pack de démo (24/12/2026) : `_write_demo` prend 30 entreprises par grande ville × métier de `ai/trades.py`
  (92 000 lignes, 41 villes), puis les sites web, un pays après l'autre. 250 000 lignes, 14,7 Mo, 27 s et
  3,3 Go de RAM sur 21,9 M d'entreprises.
