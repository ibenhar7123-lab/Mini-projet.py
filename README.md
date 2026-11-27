# Mini-projet Boutique : SQLite vs MySQL (Eclipse / PyDev)

Import : File > Import > General > Existing Projects into Workspace.

## Lancer
- `src/main.py`            : menu interactif (choix SQLite ou MySQL)
- `src/main.py --demo`     : scénario automatique SQLite (`--demo mysql` pour MySQL)
- `src/tests_dao.py`       : tests unitaires

## MySQL
1. `pip install mysql-connector-python`
2. Serveur MySQL démarré. Paramètres par défaut : localhost:3306, root, base `boutique`
   (variables d'environnement MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE).
   La base et les tables sont créées automatiquement (ou via sql/mysql_setup.sql).
3. Tests sur un vrai serveur : MYSQL_TEST=1 (base MYSQL_DATABASE, `boutique_test` par défaut ; ses tables produit/client sont VIDÉES).

## Structure
models.py (Produit, Client) · dao_base.py (interface + exceptions) · sqlite_dao.py · mysql_dao.py · main.py

## SQLite vs MySQL : différences visibles dans le code
| | SQLite | MySQL |
|---|---|---|
| Type | embarquée, fichier boutique.db | client/serveur |
| Pilote | sqlite3 (standard) | mysql-connector-python |
| Paramètres | `?` | `%s` |
| Clé auto | INTEGER PRIMARY KEY AUTOINCREMENT | INT AUTO_INCREMENT |
| Prix | REAL (float) | DECIMAL(10,2) (renvoie Decimal -> converti) |
| Erreur de connexion | rare (chemin invalide) | fréquente (serveur, identifiants) |
| Doublon | sqlite3.IntegrityError | IntegrityError, errno 1062 |
