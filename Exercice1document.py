"""Exercice 1 : mixins Horodatable et Validable (+ Serializable et Historisable)."""

import copy
import json
from abc import ABC, abstractmethod
from datetime import datetime


def _maintenant():
    """Horloge isolée dans une fonction pour pouvoir la remplacer dans les tests."""
    return datetime.now()


def _etat_public(objet):
    """Copie des attributs publics (ceux qui ne commencent pas par '_')."""
    return {
        nom: copy.deepcopy(valeur)
        for nom, valeur in vars(objet).items()
        if not nom.startswith("_")
    }


class Horodatable:
    def marquer_instant(self):
        print(f"[LOG] Action à {_maintenant()}")


class Validable(ABC):
    """Mixin abstrait : la classe qui l'utilise doit dire quels champs sont requis."""

    @abstractmethod
    def champs_requis(self):
        """Retourne les noms des attributs qui doivent être renseignés."""

    def controler(self):
        for nom in self.champs_requis():
            valeur = getattr(self, nom, None)
            if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
                raise ValueError(f"Champ obligatoire manquant : {nom}")
        print("Validation OK")


class Serializable:
    def vers_json(self):
        return json.dumps(_etat_public(self), ensure_ascii=False)


class Historisable:
    """Conserve la liste des actions effectuées (état privé, créé à la demande)."""

    @property
    def actions_memorisees(self):
        return list(self.__dict__.get("_actions", []))

    def memoriser_action(self, action):
        self.__dict__.setdefault("_actions", []).append((_maintenant(), action))


class Document(Horodatable, Validable, Serializable, Historisable):
    def __init__(self, intitule, corps):
        self.intitule = intitule
        self.corps = corps

    def champs_requis(self):
        return ("intitule",)

    def enregistrer(self):
        self.marquer_instant()
        self.controler()
        self.memoriser_action("enregistrement")
        print(f"Document '{self.intitule}' sauvegardé.")


if __name__ == "__main__":
    rapport = Document("Rapport", "Contenu important")
    rapport.enregistrer()
    print(rapport.vers_json())