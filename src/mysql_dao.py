"""Étape 3 : implémentation MySQL (serveur distant). Même interface que SqliteDAO.

Pilote requis :  pip install mysql-connector-python
"""
import re

try:
    import mysql.connector as mysql_connector
except ImportError:                       # pilote non installé
    mysql_connector = None

from dao_base import BoutiqueDAO, BaseInaccessibleError, BoutiqueError, DoublonError, IntrouvableError
from models import Produit, Client

TABLES = [
    """CREATE TABLE IF NOT EXISTS produit (
        id   INT AUTO_INCREMENT PRIMARY KEY,
        nom  VARCHAR(100)  NOT NULL,
        prix DECIMAL(10,2) NOT NULL CHECK (prix >= 0)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS client (
        id    INT AUTO_INCREMENT PRIMARY KEY,
        nom   VARCHAR(100) NOT NULL,
        email VARCHAR(150) NOT NULL UNIQUE
    ) ENGINE=InnoDB""",
]
ERR_DOUBLON = 1062


class MySQLDAO(BoutiqueDAO):
    def __init__(self, host="localhost", port=3306, user="root", password="", database="boutique"):
        if mysql_connector is None:
            raise BaseInaccessibleError("Pilote MySQL absent : pip install mysql-connector-python")
        if not re.fullmatch(r"[A-Za-z0-9_]+", database):
            raise BaseInaccessibleError("Nom de base invalide (lettres, chiffres, _ uniquement).")
        try:
            self.conn = mysql_connector.connect(host=host, port=port, user=user, password=password,
                                                connection_timeout=5)
            cur = self.conn.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4")
            cur.close()
            self.conn.database = database
            for ddl in TABLES:
                self._executer(ddl)
        except mysql_connector.Error as e:
            raise BaseInaccessibleError(f"MySQL inaccessible ({user}@{host}:{port}) : {e}") from e

    def _executer(self, sql, params=(), lecture=False):
        """Retourne (lignes, lastrowid, rowcount)."""
        cur = None
        try:
            cur = self.conn.cursor()
            cur.execute(sql, params)
            lignes = cur.fetchall() if lecture else None
            self.conn.commit()
            return lignes, cur.lastrowid, cur.rowcount
        except mysql_connector.IntegrityError as e:
            self.conn.rollback()
            if getattr(e, "errno", None) == ERR_DOUBLON:
                raise DoublonError(f"Doublon : {e}") from e
            raise BoutiqueError(f"Contrainte violée : {e}") from e
        except mysql_connector.Error as e:
            raise BoutiqueError(f"Erreur MySQL : {e}") from e
        finally:
            if cur is not None:
                cur.close()

    # --- produits  (placeholders %s au lieu de ?)
    def ajouter_produit(self, produit):
        _, rid, _ = self._executer("INSERT INTO produit (nom, prix) VALUES (%s, %s)", (produit.nom, produit.prix))
        produit.id = rid
        return produit

    def lister_produits(self):
        lignes, _, _ = self._executer("SELECT id, nom, prix FROM produit ORDER BY id", lecture=True)
        return [Produit(i, n, float(p)) for i, n, p in lignes]     # DECIMAL -> float

    def modifier_prix_produit(self, id_produit, nouveau_prix):
        Produit(id_produit, "x", nouveau_prix)
        _, _, n = self._executer("UPDATE produit SET prix = %s WHERE id = %s", (float(nouveau_prix), id_produit))
        if n == 0:
            raise IntrouvableError(f"Produit #{id_produit} introuvable.")

    def supprimer_produit(self, id_produit):
        _, _, n = self._executer("DELETE FROM produit WHERE id = %s", (id_produit,))
        if n == 0:
            raise IntrouvableError(f"Produit #{id_produit} introuvable.")

    # --- clients
    def ajouter_client(self, client):
        try:
            _, rid, _ = self._executer("INSERT INTO client (nom, email) VALUES (%s, %s)", (client.nom, client.email))
        except DoublonError as e:
            raise DoublonError(f"L'e-mail '{client.email}' existe déjà.") from e
        client.id = rid
        return client

    def lister_clients(self):
        lignes, _, _ = self._executer("SELECT id, nom, email FROM client ORDER BY id", lecture=True)
        return [Client(*l) for l in lignes]

    def rechercher_client_par_email(self, email):
        lignes, _, _ = self._executer("SELECT id, nom, email FROM client WHERE email = %s",
                                      (email.strip().lower(),), lecture=True)
        return Client(*lignes[0]) if lignes else None

    def supprimer_client(self, id_client):
        _, _, n = self._executer("DELETE FROM client WHERE id = %s", (id_client,))
        if n == 0:
            raise IntrouvableError(f"Client #{id_client} introuvable.")

    def fermer(self):
        try:
            self.conn.close()
        except mysql_connector.Error:
            pass
