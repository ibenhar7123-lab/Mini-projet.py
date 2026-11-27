"""Étape 2 : implémentation SQLite (base embarquée, fichier boutique.db)."""
import sqlite3

from dao_base import BoutiqueDAO, BaseInaccessibleError, BoutiqueError, DoublonError, IntrouvableError
from models import Produit, Client

SCHEMA = """
CREATE TABLE IF NOT EXISTS produit (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    nom  TEXT NOT NULL,
    prix REAL NOT NULL CHECK (prix >= 0)
);
CREATE TABLE IF NOT EXISTS client (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nom   TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
"""


class SqliteDAO(BoutiqueDAO):
    def __init__(self, chemin="boutique.db"):
        try:
            self.conn = sqlite3.connect(chemin)
            self.conn.executescript(SCHEMA)
        except sqlite3.Error as e:
            raise BaseInaccessibleError(f"SQLite inaccessible ({chemin}) : {e}") from e

    # --- outil interne : exécute, valide (commit) et traduit les erreurs
    def _executer(self, sql, params=(), lecture=False):
        try:
            with self.conn:                      # commit / rollback automatique
                cur = self.conn.execute(sql, params)
                return cur.fetchall() if lecture else cur
        except sqlite3.IntegrityError as e:
            raise DoublonError(f"Contrainte violée : {e}") from e
        except sqlite3.Error as e:
            raise BoutiqueError(f"Erreur SQLite : {e}") from e

    # --- produits
    def ajouter_produit(self, produit):
        cur = self._executer("INSERT INTO produit (nom, prix) VALUES (?, ?)", (produit.nom, produit.prix))
        produit.id = cur.lastrowid
        return produit

    def lister_produits(self):
        lignes = self._executer("SELECT id, nom, prix FROM produit ORDER BY id", lecture=True)
        return [Produit(*l) for l in lignes]

    def modifier_prix_produit(self, id_produit, nouveau_prix):
        Produit(id_produit, "x", nouveau_prix)           # réutilise la validation du modèle
        cur = self._executer("UPDATE produit SET prix = ? WHERE id = ?", (float(nouveau_prix), id_produit))
        if cur.rowcount == 0:
            raise IntrouvableError(f"Produit #{id_produit} introuvable.")

    def supprimer_produit(self, id_produit):
        cur = self._executer("DELETE FROM produit WHERE id = ?", (id_produit,))
        if cur.rowcount == 0:
            raise IntrouvableError(f"Produit #{id_produit} introuvable.")

    # --- clients
    def ajouter_client(self, client):
        try:
            cur = self._executer("INSERT INTO client (nom, email) VALUES (?, ?)", (client.nom, client.email))
        except DoublonError as e:
            raise DoublonError(f"L'e-mail '{client.email}' existe déjà.") from e
        client.id = cur.lastrowid
        return client

    def lister_clients(self):
        lignes = self._executer("SELECT id, nom, email FROM client ORDER BY id", lecture=True)
        return [Client(*l) for l in lignes]

    def rechercher_client_par_email(self, email):
        lignes = self._executer("SELECT id, nom, email FROM client WHERE email = ?",
                                (email.strip().lower(),), lecture=True)
        return Client(*lignes[0]) if lignes else None

    def supprimer_client(self, id_client):
        cur = self._executer("DELETE FROM client WHERE id = ?", (id_client,))
        if cur.rowcount == 0:
            raise IntrouvableError(f"Client #{id_client} introuvable.")

    def fermer(self):
        self.conn.close()
