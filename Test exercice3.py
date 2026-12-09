import contextlib
import datetime
import io
import unittest
from unittest.mock import patch

import exercice3_tache as module
from exercice3_tache import HistoriqueMixin, JournalisationMixin, Tache, ValidationMixin

INSTANT = datetime.datetime(2025, 6, 17, 14, 50, 0, 1)
TEXTE_INSTANT = "2025-06-17 14:50:00.000001"


def capturer(fonction, *args):
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        fonction(*args)
    return tampon.getvalue()


class BaseTest(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(module, "_maintenant", return_value=INSTANT)
        patcher.start()
        self.addCleanup(patcher.stop)

    def creer(self, *args):
        tampon = io.StringIO()
        with contextlib.redirect_stdout(tampon):
            tache = Tache(*args)
        return tache, tampon.getvalue()


class TestCreation(BaseTest):
    def test_creation_journalisee(self):
        tache, sortie = self.creer("Rapport", "Brouillon")
        self.assertEqual(
            sortie, f"[JOURNAL] {TEXTE_INSTANT} : Création de la tâche 'Rapport'\n"
        )

    def test_champs_et_date_de_creation(self):
        tache, _ = self.creer("Rapport", "Brouillon")
        self.assertEqual(tache.intitule, "Rapport")
        self.assertEqual(tache.detail, "Brouillon")
        self.assertEqual(tache.cree_le, INSTANT)

    def test_detail_facultatif(self):
        tache, _ = self.creer("Rapport")
        self.assertEqual(tache.detail, "")

    def test_intitule_vide_refuse_sans_journal(self):
        for valeur in ("", "   ", "\t\n"):
            with self.subTest(valeur=valeur):
                tampon = io.StringIO()
                with contextlib.redirect_stdout(tampon):
                    with self.assertRaises(ValueError):
                        Tache(valeur)
                self.assertEqual(tampon.getvalue(), "")

    def test_intitule_absent_ou_de_mauvais_type(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                Tache(None)
            for valeur in (123, ["x"], 4.5, True):
                with self.subTest(valeur=valeur):
                    with self.assertRaises(TypeError):
                        Tache(valeur)

    def test_detail_de_mauvais_type(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(TypeError):
                Tache("Rapport", None)
            with self.assertRaises(TypeError):
                Tache("Rapport", 42)


class TestValidationPermanente(BaseTest):
    def test_modification_invalide_de_l_intitule(self):
        tache, _ = self.creer("Rapport")
        for valeur in ("", "  ", None):
            with self.subTest(valeur=valeur):
                with self.assertRaises(ValueError):
                    tache.intitule = valeur
        self.assertEqual(tache.intitule, "Rapport")  # ancienne valeur conservée

    def test_modification_valide_de_l_intitule(self):
        tache, _ = self.creer("Rapport")
        tache.intitule = "Rapport final"
        self.assertEqual(tache.intitule, "Rapport final")

    def test_verifier(self):
        tache, _ = self.creer("Rapport")
        tache.verifier()  # ne lève rien

    def test_verifier_attribut_absent(self):
        class Fiche(ValidationMixin):
            champs_obligatoires = ("nom",)

        with self.assertRaises(ValueError):
            Fiche().verifier()


class TestActualisation(BaseTest):
    def setUp(self):
        super().setUp()
        self.tache, _ = self.creer("Rapport", "V1")

    def test_mise_a_jour_et_journal(self):
        sortie = capturer(self.tache.actualiser, "V2")
        self.assertEqual(self.tache.detail, "V2")
        self.assertEqual(
            sortie, f"[JOURNAL] {TEXTE_INSTANT} : Mise à jour de la tâche 'Rapport'\n"
        )

    def test_ancienne_version_archivee(self):
        capturer(self.tache.actualiser, "V2")
        self.assertEqual(self.tache.versions_anterieures, [(INSTANT, "V1")])

    def test_toutes_les_versions_dans_l_ordre(self):
        for texte in ("V2", "V3", "V4"):
            capturer(self.tache.actualiser, texte)
        textes = [version for _, version in self.tache.versions_anterieures]
        self.assertEqual(textes, ["V1", "V2", "V3"])
        self.assertEqual(self.tache.detail, "V4")

    def test_aucun_changement(self):
        sortie = capturer(self.tache.actualiser, "V1")
        self.assertIn("Aucune modification", sortie)
        self.assertEqual(self.tache.versions_anterieures, [])

    def test_valeur_invalide_laisse_l_etat_intact(self):
        for valeur in (None, 42, ["x"]):
            with self.subTest(valeur=valeur):
                with self.assertRaises(TypeError):
                    self.tache.actualiser(valeur)
        self.assertEqual(self.tache.detail, "V1")
        self.assertEqual(self.tache.versions_anterieures, [])

    def test_detail_vide_autorise(self):
        capturer(self.tache.actualiser, "")
        self.assertEqual(self.tache.detail, "")
        self.assertEqual(self.tache.versions_anterieures, [(INSTANT, "V1")])

    def test_historique_retourne_une_copie(self):
        capturer(self.tache.actualiser, "V2")
        self.tache.versions_anterieures.clear()
        self.assertEqual(len(self.tache.versions_anterieures), 1)


class TestAffichageHistorique(BaseTest):
    def test_sans_version(self):
        tache, _ = self.creer("Rapport", "V1")
        self.assertEqual(capturer(tache.montrer_versions), "Aucune version antérieure.\n")

    def test_avec_versions(self):
        tache, _ = self.creer("Rapport", "V1")
        capturer(tache.actualiser, "V2")
        capturer(tache.actualiser, "V3")
        lignes = capturer(tache.montrer_versions).splitlines()
        self.assertEqual(
            lignes,
            [
                f"Version 1 (remplacée le {TEXTE_INSTANT}) : V1",
                f"Version 2 (remplacée le {TEXTE_INSTANT}) : V2",
            ],
        )


class TestComposition(BaseTest):
    def test_aucune_hierarchie_entre_mixins(self):
        self.assertEqual(
            Tache.__bases__, (ValidationMixin, HistoriqueMixin, JournalisationMixin)
        )
        mixins = (ValidationMixin, HistoriqueMixin, JournalisationMixin)
        for mixin in mixins:
            for autre in mixins:
                if mixin is not autre:
                    self.assertFalse(issubclass(mixin, autre))

    def test_historique_reutilisable_seul(self):
        class Note(HistoriqueMixin):
            pass

        note = Note()
        note.archiver("ancien texte")
        with patch.object(module, "_maintenant", return_value=INSTANT):
            note.archiver("autre")
        self.assertEqual([v for _, v in note.versions_anterieures], ["ancien texte", "autre"])

    def test_validation_reutilisable_sur_une_autre_classe(self):
        class Contact(ValidationMixin):
            champs_obligatoires = ("nom",)

            def __init__(self, nom):
                self.nom = nom

        self.assertEqual(Contact("Sara").nom, "Sara")
        with self.assertRaises(ValueError):
            Contact("")

    def test_journalisation_reutilisable_seule(self):
        class Service(JournalisationMixin):
            pass

        self.assertEqual(
            capturer(Service().tracer, "ok"), f"[JOURNAL] {TEXTE_INSTANT} : ok\n"
        )

    def test_etat_interne_absent_des_attributs_publics(self):
        tache, _ = self.creer("Rapport", "V1")
        capturer(tache.actualiser, "V2")
        publics = [nom for nom in vars(tache) if not nom.startswith("_")]
        self.assertEqual(publics, ["intitule", "detail", "cree_le"])


if __name__ == "__main__":
    unittest.main(verbosity=2)