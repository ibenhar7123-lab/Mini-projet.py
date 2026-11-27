"""Étape 1 : classes métier."""


class Produit:
    def __init__(self, id, nom, prix):
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom du produit est obligatoire.")
        self.id = id
        self.nom = nom.strip()
        self.prix = prix            # validé par le setter

    @property
    def prix(self):
        return self._prix

    @prix.setter
    def prix(self, valeur):
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or valeur < 0:
            raise ValueError("Le prix doit être un nombre positif ou nul.")
        self._prix = float(valeur)

    def __str__(self):
        return f"Produit #{self.id} : {self.nom} — {self.prix:.2f} €"

    def __repr__(self):
        return f"Produit({self.id!r}, {self.nom!r}, {self.prix!r})"

    def __eq__(self, autre):
        return isinstance(autre, Produit) and (self.id, self.nom, self.prix) == (autre.id, autre.nom, autre.prix)

    __hash__ = None


class Client:
    def __init__(self, id, nom, email):
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom du client est obligatoire.")
        if not isinstance(email, str) or "@" not in email.strip().strip("@"):
            raise ValueError("Adresse e-mail invalide.")
        self.id = id
        self.nom = nom.strip()
        self.email = email.strip().lower()

    def __str__(self):
        return f"Client #{self.id} : {self.nom} <{self.email}>"

    def __repr__(self):
        return f"Client({self.id!r}, {self.nom!r}, {self.email!r})"

    def __eq__(self, autre):
        return isinstance(autre, Client) and (self.id, self.nom, self.email) == (autre.id, autre.nom, autre.email)

    __hash__ = None
