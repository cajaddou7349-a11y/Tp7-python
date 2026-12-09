"""Exercice 3 : gestion de tâches composée de trois mixins (sans hiérarchie)."""

import copy
import datetime


def _maintenant():
    return datetime.datetime.now()


def _exiger_texte(nom, valeur):
    if not isinstance(valeur, str):
        raise TypeError(f"{nom} doit être une chaîne de caractères.")


class ValidationMixin:
    """Garantit que les champs obligatoires restent renseignés, à tout moment."""

    champs_obligatoires = ()

    @staticmethod
    def _controler_valeur(nom, valeur):
        if valeur is None:
            raise ValueError(f"{nom} est obligatoire.")
        _exiger_texte(nom, valeur)
        if not valeur.strip():
            raise ValueError(f"{nom} est obligatoire et ne peut pas être vide.")

    def __setattr__(self, nom, valeur):
        if nom in self.champs_obligatoires:
            self._controler_valeur(nom, valeur)
        super().__setattr__(nom, valeur)

    def verifier(self):
        for nom in self.champs_obligatoires:
            self._controler_valeur(nom, getattr(self, nom, None))


class HistoriqueMixin:
    """Conserve les versions antérieures (liste privée, créée à la demande)."""

    @property
    def versions_anterieures(self):
        return copy.deepcopy(self.__dict__.get("_versions", []))

    def archiver(self, ancienne_valeur):
        self.__dict__.setdefault("_versions", []).append(
            (_maintenant(), copy.deepcopy(ancienne_valeur))
        )


class JournalisationMixin:
    def tracer(self, message):
        print(f"[JOURNAL] {_maintenant()} : {message}")


class Tache(ValidationMixin, HistoriqueMixin, JournalisationMixin):
    champs_obligatoires = ("intitule",)

    def __init__(self, intitule, detail=""):
        _exiger_texte("detail", detail)
        self.intitule = intitule  # validé par ValidationMixin.__setattr__
        self.detail = detail
        self.cree_le = _maintenant()
        self.tracer(f"Création de la tâche '{self.intitule}'")

    def actualiser(self, nouveau_detail):
        _exiger_texte("detail", nouveau_detail)
        if nouveau_detail == self.detail:
            self.tracer(f"Aucune modification pour la tâche '{self.intitule}'")
            return
        self.archiver(self.detail)
        self.detail = nouveau_detail
        self.tracer(f"Mise à jour de la tâche '{self.intitule}'")

    def montrer_versions(self):
        versions = self.versions_anterieures
        if not versions:
            print("Aucune version antérieure.")
            return
        for rang, (instant, texte) in enumerate(versions, start=1):
            print(f"Version {rang} (remplacée le {instant}) : {texte}")


if __name__ == "__main__":
    reunion = Tache("Préparer la réunion", "Premier plan")
    reunion.actualiser("Plan détaillé")
    reunion.actualiser("Plan final")
    reunion.montrer_versions()