# Mémoire de Zoé

- Constat du 24/12/2026 : l'accueil (checklist) était encore à moitié en anglais avec un navigateur français.
- Où traduire : `web/locale/fr/62-product.json` (le dernier fichier l'emporte). Un mot à deux sens
  se règle pour un seul gabarit : `"_engage_task_new.html|Title": "Titre"`.
- Texte invisible pour l'extracteur : ternaire en minuscules, libellé Python sans `L()`, erreur
  affichée telle quelle. Mettre `|tr` (mot), `|msg` (phrase composée), `|date`, `i18n.number`.
- `test_every_interface_text_has_a_french_translation` échoue dès qu'un nouveau texte n'est pas
  traduit. Il ne voit pas un mot isolé passé sans `L()` ni `|tr` : relire aussi à l'écran.
- Vocabulaire : salariés (pas employés), fiche (record), Réglages, e-mail, boîte mail, séquence,
  opportunité, consigner un appel, traitement (job), « Non confirmé » (catch-all), « ex. : … ».
- CSV en français : point-virgule et en-têtes traduits (BOM dans toutes les langues).
- Les données (entreprises, personnes, listes déjà créées) ne se traduisent jamais.
