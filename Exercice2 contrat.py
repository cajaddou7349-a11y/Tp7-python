"""Exercice 2 : mixins Serializable, Historisable, Journalisable (+ export CSV)."""

import copy
import csv
import io
import json
from datetime import datetime


def _maintenant():
    return datetime.now()


def _etat_public(objet):
    return {
        nom: copy.deepcopy(valeur)
        for nom, valeur in vars(objet).items()
        if not nom.startswith("_")
    }


class Serializable:
    def vers_json(self):
        return json.dumps(_etat_public(self), ensure_ascii=False)

    @classmethod
    def depuis_json(cls, texte):
        donnees = json.loads(texte)
        if not isinstance(donnees, dict):
            raise ValueError("Le JSON doit décrire un objet (dictionnaire).")
        return cls(**donnees)


class Historisable:
    """Garde les états successifs de l'objet.

    L'historique est stocké dans un attribut privé (`_etats`) créé à la demande :
    il n'est donc ni sérialisé avec l'objet, ni dépendant d'un __init__ de mixin.
    """

    @property
    def etats_passes(self):
        return copy.deepcopy(self.__dict__.get("_etats", []))

    def memoriser_etat(self):
        self.__dict__.setdefault("_etats", []).append((_maintenant(), _etat_public(self)))


class Journalisable:
    def tracer(self, message):
        print(f"[Journal] {_maintenant()}: {message}")


class ExportableCsv:
    def vers_csv(self):
        donnees = _etat_public(self)
        tampon = io.StringIO()
        ecrivain = csv.writer(tampon, lineterminator="\n")
        ecrivain.writerow(donnees.keys())
        ecrivain.writerow(donnees.values())
        return tampon.getvalue()


class Contrat(Serializable, Historisable, Journalisable):
    def __init__(self, numero, libelle):
        self.numero = numero
        self.libelle = libelle

    def reviser(self, nouveau_libelle):
        self.tracer(f"Modification du contrat {self.numero}")
        self.memoriser_etat()  # état AVANT la modification
        self.libelle = nouveau_libelle


class Commande(Serializable, Journalisable, ExportableCsv):
    """Même approche appliquée à une autre classe métier, sans historique."""

    def __init__(self, numero, client, montant):
        self.numero = numero
        self.client = client
        self.montant = montant

    def regler(self):
        self.tracer(f"Règlement de la commande {self.numero}")


if __name__ == "__main__":
    contrat = Contrat(1, "Initial")
    contrat.reviser("Révisé")
    print(contrat.vers_json())
    print(Commande(7, "Sara", 120.5).vers_csv(), end="")