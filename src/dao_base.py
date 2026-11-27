"""Interface commune aux deux implémentations + exceptions métier."""
from abc import ABC, abstractmethod


class BoutiqueError(Exception):
    """Erreur de base de l'application."""


class BaseInaccessibleError(BoutiqueError):
    """Connexion impossible (serveur arrêté, mauvais identifiants, pilote absent...)."""


class DoublonError(BoutiqueError):
    """Violation d'unicité (e-mail déjà utilisé)."""


class IntrouvableError(BoutiqueError):
    """Entité inexistante."""


class BoutiqueDAO(ABC):
    # --- produits
    @abstractmethod
    def ajouter_produit(self, produit): ...
    @abstractmethod
    def lister_produits(self): ...
    @abstractmethod
    def modifier_prix_produit(self, id_produit, nouveau_prix): ...
    @abstractmethod
    def supprimer_produit(self, id_produit): ...

    # --- clients
    @abstractmethod
    def ajouter_client(self, client): ...
    @abstractmethod
    def lister_clients(self): ...
    @abstractmethod
    def rechercher_client_par_email(self, email): ...
    @abstractmethod
    def supprimer_client(self, id_client): ...

    # --- cycle de vie
    @abstractmethod
    def fermer(self): ...

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.fermer()
        return False
