# Mémoire de Karim

- Constat du 24/12/2026 : le job Release du 03/12 était un essai à blanc. La v0.2.0 n'existe pas, et « latest » est encore la v0.1.0 sous l'ancien nom LeadCommons.

## Publier une version (5 lignes)

1. Même numéro dans les 4 fichiers + section `## X.Y.Z` du CHANGELOG, puis `sh scripts/release-check.sh X.Y.Z`.
2. Fusionner sur `main`, CI verte. Attention : `main` alimente déjà la démo Vercel et les installateurs en une ligne.
3. Accord du fondateur, puis Actions > Release > Run workflow sur `main`, `dry_run` décoché (le nom du run dit « DRY RUN » ou « Publish »).
4. Attendre aussi « Desktop apps », lancé à part : la version existe quelques minutes sans ses installateurs.
5. Vérifier : `releases/latest` a .exe, .dmg, .deb et .AppImage ; ghcr a `X.Y.Z` et `latest` ; `install.sh` installe le tag.

## Pièges (24/12/2026)

- PowerShell : `irm | Where-Object` reçoit toute la liste d'un bloc ; mettre `(irm ...)`. La CI ne le voit pas, elle fixe `PEPITE_VERSION`.
- La commande `leadcommons` reste un alias : sans elle, un serveur v0.1.0 ne démarre plus après `docker compose pull`.
- Mise à jour v0.1.0 -> 0.3.0 et retour arrière essayés (SQLite, Postgres) : données gardées. Refaire si une colonne change.
- Pack démo : trié par site web d'abord, donc 0 restaurant à Marseille même après reconstruction (`merge._write_demo`).
- packs.yml : seul `edgar_bulk` peut échouer sans rougir le run ; SEC veut le secret `EDGAR_CONTACT_EMAIL`.
- Docker ici : `dockerd --data-root <scratchpad>` marche ; ajouter le certificat du proxy à l'étape de build.
