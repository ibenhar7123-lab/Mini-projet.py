import os
import unittest
from unittest import mock

import mysql_dao
from dao_base import (BoutiqueDAO, BaseInaccessibleError, DoublonError, IntrouvableError, BoutiqueError)
from models import Produit, Client
from mysql_dao import MySQLDAO
from sqlite_dao import SqliteDAO


class TestModeles(unittest.TestCase):
    def test_str(self):
        self.assertEqual(str(Produit(1, "Stylo", 1.5)), "Produit #1 : Stylo — 1.50 €")
        self.assertEqual(str(Client(2, "Alice", "A@x.com")), "Client #2 : Alice <a@x.com>")

    def test_validation(self):
        for args in [(1, "", 1), (1, "A", -1), (1, "A", "x"), (1, "A", True)]:
            with self.assertRaises(ValueError):
                Produit(*args)
        for args in [(1, "", "a@b.c"), (1, "A", "pas-un-mail"), (1, "A", None)]:
            with self.assertRaises(ValueError):
                Client(*args)


class ContratDAO:
    """Tests communs : exécutés sur SQLite, et sur MySQL si un serveur est fourni."""

    def test_produits(self):
        p = self.dao.ajouter_produit(Produit(None, "Stylo", 1.5))
        self.assertIsNotNone(p.id)
        self.dao.ajouter_produit(Produit(None, "Cahier", 3.2))
        self.assertEqual([x.nom for x in self.dao.lister_produits()], ["Stylo", "Cahier"])
        self.dao.modifier_prix_produit(p.id, 2)
        self.assertEqual(self.dao.lister_produits()[0].prix, 2.0)

    def test_modifier_prix_invalide_ou_inconnu(self):
        with self.assertRaises(IntrouvableError):
            self.dao.modifier_prix_produit(999, 1)
        p = self.dao.ajouter_produit(Produit(None, "A", 1))
        with self.assertRaises(ValueError):
            self.dao.modifier_prix_produit(p.id, -5)

    def test_clients_et_recherche(self):
        self.dao.ajouter_client(Client(None, "Alice", "alice@x.com"))
        self.assertEqual(self.dao.rechercher_client_par_email("ALICE@x.com").nom, "Alice")
        self.assertIsNone(self.dao.rechercher_client_par_email("nobody@x.com"))
        self.assertEqual(len(self.dao.lister_clients()), 1)

    def test_email_doublon(self):
        self.dao.ajouter_client(Client(None, "A", "a@x.com"))
        with self.assertRaises(DoublonError):
            self.dao.ajouter_client(Client(None, "B", "a@x.com"))
        self.assertEqual(len(self.dao.lister_clients()), 1)

    def test_injection_sql_neutralisee(self):
        self.dao.ajouter_client(Client(None, "A", "a@x.com"))
        self.assertIsNone(self.dao.rechercher_client_par_email("' OR '1'='1"))
        p = self.dao.ajouter_produit(Produit(None, "x'); DROP TABLE produit;--", 1))
        self.assertEqual(self.dao.lister_produits()[0].nom, p.nom)

    def test_suppression(self):
        p = self.dao.ajouter_produit(Produit(None, "A", 1))
        self.dao.supprimer_produit(p.id)
        self.assertEqual(self.dao.lister_produits(), [])
        with self.assertRaises(IntrouvableError):
            self.dao.supprimer_produit(p.id)
        with self.assertRaises(IntrouvableError):
            self.dao.supprimer_client(42)


class TestSqlite(ContratDAO, unittest.TestCase):
    def setUp(self):
        self.dao = SqliteDAO(":memory:")
        self.addCleanup(self.dao.fermer)

    def test_persistance_fichier(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            chemin = os.path.join(d, "b.db")
            with SqliteDAO(chemin) as dao:
                dao.ajouter_produit(Produit(None, "Stylo", 1.5))
            with SqliteDAO(chemin) as dao:
                self.assertEqual(len(dao.lister_produits()), 1)

    def test_base_inaccessible(self):
        with self.assertRaises(BaseInaccessibleError):
            SqliteDAO("/dossier/inexistant/boutique.db")


@unittest.skipUnless(os.environ.get("MYSQL_TEST") == "1", "définir MYSQL_TEST=1 (+ MYSQL_*) pour tester un vrai serveur")
class TestMysqlReel(ContratDAO, unittest.TestCase):
    def setUp(self):
        self.dao = MySQLDAO(host=os.environ.get("MYSQL_HOST", "localhost"),
                            user=os.environ.get("MYSQL_USER", "root"),
                            password=os.environ.get("MYSQL_PASSWORD", ""),
                            database=os.environ.get("MYSQL_DATABASE", "boutique_test"))
        self.dao._executer("DELETE FROM produit")
        self.dao._executer("DELETE FROM client")
        self.addCleanup(self.dao.fermer)


class TestInterface(unittest.TestCase):
    def test_memes_methodes_publiques(self):
        def publiques(c):
            return {n for n in dir(c) if not n.startswith("_") and callable(getattr(c, n))}
        self.assertEqual(publiques(SqliteDAO), publiques(MySQLDAO))
        self.assertTrue(issubclass(SqliteDAO, BoutiqueDAO) and issubclass(MySQLDAO, BoutiqueDAO))


class FausseErreur(Exception):
    def __init__(self, msg="", errno=None):
        super().__init__(msg)
        self.errno = errno


class FauxMysql:
    """Faux module mysql.connector pour tester MySQLDAO sans serveur."""
    Error = FausseErreur

    class IntegrityError(FausseErreur):
        pass

    def __init__(self):
        self.connect = mock.MagicMock()


class TestMysqlSansServeur(unittest.TestCase):
    def test_pilote_absent(self):
        with mock.patch.object(mysql_dao, "mysql_connector", None):
            with self.assertRaises(BaseInaccessibleError):
                MySQLDAO()

    def test_serveur_injoignable(self):
        faux = FauxMysql()
        faux.connect.side_effect = FausseErreur("Connection refused")
        with mock.patch.object(mysql_dao, "mysql_connector", faux):
            with self.assertRaises(BaseInaccessibleError):
                MySQLDAO()

    def test_nom_de_base_dangereux_refuse(self):
        with mock.patch.object(mysql_dao, "mysql_connector", FauxMysql()):
            with self.assertRaises(BaseInaccessibleError):
                MySQLDAO(database="x`; DROP DATABASE y;--")

    def test_requetes_parametrees_et_id(self):
        faux = FauxMysql()
        cur = faux.connect.return_value.cursor.return_value
        cur.lastrowid = 7
        with mock.patch.object(mysql_dao, "mysql_connector", faux):
            dao = MySQLDAO()
            cur.execute.reset_mock()
            p = dao.ajouter_produit(Produit(None, "Stylo", 1.5))
        self.assertEqual(p.id, 7)
        cur.execute.assert_called_once_with("INSERT INTO produit (nom, prix) VALUES (%s, %s)", ("Stylo", 1.5))

    def test_doublon_traduit(self):
        faux = FauxMysql()
        cur = faux.connect.return_value.cursor.return_value
        with mock.patch.object(mysql_dao, "mysql_connector", faux):
            dao = MySQLDAO()
            cur.execute.side_effect = FauxMysql.IntegrityError("Duplicate entry", errno=1062)
            with self.assertRaises(DoublonError):
                dao.ajouter_client(Client(None, "A", "a@x.com"))

    def test_decimal_converti_en_float(self):
        from decimal import Decimal
        faux = FauxMysql()
        cur = faux.connect.return_value.cursor.return_value
        with mock.patch.object(mysql_dao, "mysql_connector", faux):
            dao = MySQLDAO()
            cur.fetchall.return_value = [(1, "Stylo", Decimal("1.50"))]
            self.assertEqual(dao.lister_produits(), [Produit(1, "Stylo", 1.5)])


if __name__ == "__main__":
    unittest.main()
