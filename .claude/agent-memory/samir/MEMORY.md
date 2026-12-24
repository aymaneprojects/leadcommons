# Mémoire de Samir

- Tout POST passe par `pages.csrf`. Les chemins publics sont listés dans `web/auth.py`.
- 24/12/2026 : audit complet, tests dans `tests/test_security.py`. L'API JSON a son contrôle
  d'origine (`api._same_site`) ; un jeton d'API en dispense.
- Tout nouveau code qui lit un site inconnu passe par `net.public_only(client)`. `transport=` dans
  httpx coupe les proxys d'environnement : ne pas s'en servir pour ça.
- `sitescan` vérifie l'adresse mais ne l'épingle pas (raccourci assumé : lancé en CI, pas par l'app).
- Une nouvelle sortie de données (API, export, webhook) doit tester `is_suppressed` sur l'adresse ET
  le domaine de la personne.
- Webhooks et boîtes mail vers une IP privée : voulu (n8n, serveur mail local).
