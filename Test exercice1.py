import contextlib
import io
import unittest
from datetime import datetime
from unittest.mock import patch

import exercice1_document as module
from exercice1_document import Document, Historisable, Horodatable, Serializable, Validable

INSTANT = datetime(2025, 6, 17, 14, 30, 12, 123456)


def capturer(fonction):
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        fonction()
    return tampon.getvalue()


class TestDocument(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(module, "_maintenant", return_value=INSTANT)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.rapport = Document("Rapport", "Contenu important")

    def test_sortie_conforme_a_l_enonce(self):
        lignes = capturer(self.rapport.enregistrer).splitlines()
        self.assertEqual(
            lignes,
            [
                "[LOG] Action à 2025-06-17 14:30:12.123456",
                "Validation OK",
                "Document 'Rapport' sauvegardé.",
            ],
        )

    def test_intitule_manquant(self):
        for valeur in ("", "   ", None):
            with self.subTest(valeur=valeur):
                document = Document(valeur, "texte")
                tampon = io.StringIO()
                with contextlib.redirect_stdout(tampon):
                    with self.assertRaises(ValueError) as ctx:
                        document.enregistrer()
                self.assertIn("intitule", str(ctx.exception))
                self.assertIn("[LOG]", tampon.getvalue())  # l'horodatage précède le contrôle
                self.assertNotIn("sauvegardé", tampon.getvalue())

    def test_corps_vide_autorise(self):
        sortie = capturer(Document("Titre", "").enregistrer)
        self.assertIn("sauvegardé", sortie)

    def test_composition_sans_hierarchie(self):
        self.assertEqual(
            Document.__bases__, (Horodatable, Validable, Serializable, Historisable)
        )
        self.assertFalse(issubclass(Horodatable, Validable))
        self.assertFalse(issubclass(Serializable, Historisable))

    def test_vers_json(self):
        self.assertEqual(
            self.rapport.vers_json(),
            '{"intitule": "Rapport", "corps": "Contenu important"}',
        )

    def test_vers_json_conserve_les_accents(self):
        self.assertIn("Réunion", Document("Réunion", "x").vers_json())

    def test_vers_json_sans_etat_interne(self):
        capturer(self.rapport.enregistrer)  # crée l'historique privé
        self.assertEqual(
            self.rapport.vers_json(),
            '{"intitule": "Rapport", "corps": "Contenu important"}',
        )

    def test_historique_des_actions(self):
        self.assertEqual(self.rapport.actions_memorisees, [])
        capturer(self.rapport.enregistrer)
        capturer(self.rapport.enregistrer)
        self.assertEqual(
            self.rapport.actions_memorisees,
            [(INSTANT, "enregistrement"), (INSTANT, "enregistrement")],
        )

    def test_historique_retourne_une_copie(self):
        capturer(self.rapport.enregistrer)
        self.rapport.actions_memorisees.clear()
        self.assertEqual(len(self.rapport.actions_memorisees), 1)

    def test_action_non_memorisee_si_validation_echoue(self):
        document = Document("", "x")
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                document.enregistrer()
        self.assertEqual(document.actions_memorisees, [])


class TestMixinsIndependants(unittest.TestCase):
    def test_horodatable_seul(self):
        class Machine(Horodatable):
            pass

        with patch.object(module, "_maintenant", return_value=INSTANT):
            sortie = capturer(Machine().marquer_instant)
        self.assertEqual(sortie, "[LOG] Action à 2025-06-17 14:30:12.123456\n")

    def test_validable_est_abstrait(self):
        with self.assertRaises(TypeError):
            Validable()

        class Incomplet(Validable):
            pass

        with self.assertRaises(TypeError):
            Incomplet()

    def test_validable_implemente(self):
        class Fiche(Validable):
            def __init__(self, nom=None):
                if nom is not None:
                    self.nom = nom

            def champs_requis(self):
                return ("nom",)

        with contextlib.redirect_stdout(io.StringIO()):
            Fiche("ok").controler()
            with self.assertRaises(ValueError):
                Fiche().controler()  # attribut absent


if __name__ == "__main__":
    unittest.main(verbosity=2)