# Galerie Android

Adaptation ARM64 de [Lightforge](https://github.com/LibreStatic/lightforge/tree/89e09cc458620ba4fd199176e8d80bfbc5937b2a) sous licence Apache 2.0.

GitHub Actions récupère une révision fixe, applique les modifications de `prepare.py` et produit un APK non signé. Les modifications portent sur le nom, les icônes, le filtrage ARM64 et la recherche de mises à jour dans « À propos ». Les mentions de licence d’origine restent dans l’application.

La signature reste locale. Avant signature, ajouter `assets/galerie-feed.txt` contenant la racine HTTPS du serveur de mise à jour terminée par une barre oblique, puis aligner le paquet. Ne jamais déposer de clés ni de configuration privée ici.
