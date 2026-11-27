"""Étape 4 : menu CLI pour tester les deux implémentations.

Usage :  python main.py            -> menu interactif
         python main.py --demo     -> scénario automatique sur SQLite
         python main.py --demo mysql  -> idem sur MySQL (variables MYSQL_*)
"""
import os
import sys

from dao_base import BoutiqueError, BaseInaccessibleError
from models import Produit, Client
from sqlite_dao import SqliteDAO
from mysql_dao import MySQLDAO

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "boutique.db")


def config_mysql(interactif=True):
    cfg = {
        "host": os.environ.get("MYSQL_HOST", "localhost"),
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", ""),
        "database": os.environ.get("MYSQL_DATABASE", "boutique"),
    }
    if interactif:
        for cle in ("host", "user"):
            saisie = input(f"MySQL {cle} [{cfg[cle]}] : ").strip()
            if saisie:
                cfg[cle] = saisie
        if "MYSQL_PASSWORD" not in os.environ:
            cfg["password"] = input("MySQL mot de passe : ")
    return cfg


def ouvrir(choix, interactif=True):
    """Fabrique : retourne un DAO (même interface quelle que soit la base)."""
    if choix == "sqlite":
        return SqliteDAO(os.path.normpath(DB_PATH))
    return MySQLDAO(**config_mysql(interactif))


def saisir_nombre(invite):
    return float(input(invite).replace(",", "."))


def saisir_entier(invite):
    return int(input(invite))


ACTIONS = {
    "1": ("Ajouter un produit", lambda d: print("->", d.ajouter_produit(
        Produit(None, input("Nom : "), saisir_nombre("Prix : "))))),
    "2": ("Lister les produits", lambda d: [print(" ", p) for p in d.lister_produits()] or None),
    "3": ("Modifier le prix d'un produit", lambda d: (
        d.modifier_prix_produit(saisir_entier("Id produit : "), saisir_nombre("Nouveau prix : ")),
        print("-> prix modifié"))),
    "4": ("Supprimer un produit", lambda d: (d.supprimer_produit(saisir_entier("Id produit : ")),
                                              print("-> supprimé"))),
    "5": ("Ajouter un client", lambda d: print("->", d.ajouter_client(
        Client(None, input("Nom : "), input("Email : "))))),
    "6": ("Lister les clients", lambda d: [print(" ", c) for c in d.lister_clients()] or None),
    "7": ("Rechercher un client par email", lambda d: print(
        "->", d.rechercher_client_par_email(input("Email : ")) or "aucun client trouvé")),
    "8": ("Supprimer un client", lambda d: (d.supprimer_client(saisir_entier("Id client : ")),
                                             print("-> supprimé"))),
}


def menu(dao):
    while True:
        print("\n--- Menu ---")
        for k, (libelle, _) in ACTIONS.items():
            print(f" {k}. {libelle}")
        print(" 0. Changer de base / quitter")
        choix = input("Choix : ").strip()
        if choix == "0":
            return
        if choix not in ACTIONS:
            print("Choix invalide.")
            continue
        try:
            ACTIONS[choix][1](dao)
        except ValueError as e:                  # saisie ou donnée invalide
            print("Saisie invalide :", e)
        except BoutiqueError as e:               # erreur base de données
            print("Erreur :", e)


def demo(dao):
    print(f"Démo sur {type(dao).__name__}")
    stylo = dao.ajouter_produit(Produit(None, "Stylo", 1.5))
    dao.ajouter_produit(Produit(None, "Cahier", 3.2))
    dao.modifier_prix_produit(stylo.id, 1.8)
    for p in dao.lister_produits():
        print(" ", p)
    dao.ajouter_client(Client(None, "Alice", "alice@example.com"))
    print(" ", dao.rechercher_client_par_email("ALICE@example.com"))
    try:
        dao.ajouter_client(Client(None, "Alice bis", "alice@example.com"))
    except BoutiqueError as e:
        print("  Erreur attendue :", e)


def main():
    args = sys.argv[1:]
    if args and args[0] == "--demo":
        choix = args[1] if len(args) > 1 else "sqlite"
        try:
            with ouvrir(choix, interactif=False) as dao:
                demo(dao)
        except BaseInaccessibleError as e:
            print("Base inaccessible :", e)
            sys.exit(1)
        return

    while True:
        print("\n=== Boutique ===\n 1. SQLite\n 2. MySQL\n 0. Quitter")
        choix = input("Base : ").strip()
        if choix == "0":
            break
        if choix not in ("1", "2"):
            print("Choix invalide.")
            continue
        try:
            with ouvrir("sqlite" if choix == "1" else "mysql") as dao:
                print("Connexion établie :", type(dao).__name__)
                menu(dao)
        except BaseInaccessibleError as e:
            print("Base inaccessible :", e)


if __name__ == "__main__":
    main()
