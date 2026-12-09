import contextlib
import io
import json
import unittest
from datetime import datetime
from unittest.mock import patch

import exercice2_contrat as module
from exercice2_contrat import (
    Commande,
    Contrat,
    ExportableCsv,
    Historisable,
    Journalisable,
    Serializable,
)

INSTANT = datetime(2025, 6, 17, 14, 40, 12, 543210)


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


class TestContrat(BaseTest):
    def setUp(self):
        super().setUp()
        self.contrat = Contrat(1, "Initial")

    def test_journal_de_modification(self):
        sortie = capturer(self.contrat.reviser, "Révisé")
        self.assertEqual(
            sortie,
            "[Journal] 2025-06-17 14:40:12.543210: Modification du contrat 1\n",
        )

    def test_modification_appliquee(self):
        capturer(self.contrat.reviser, "Révisé")
        self.assertEqual(self.contrat.libelle, "Révisé")

    def test_json_apres_modification(self):
        capturer(self.contrat.reviser, "Révisé")
        self.assertEqual(
            self.contrat.vers_json(), '{"numero": 1, "libelle": "Révisé"}'
        )

    def test_json_fonctionne_malgre_les_dates_de_l_historique(self):
        capturer(self.contrat.reviser, "A")
        capturer(self.contrat.reviser, "B")
        donnees = json.loads(self.contrat.vers_json())
        self.assertEqual(set(donnees), {"numero", "libelle"})

    def test_etat_memorise_avant_modification(self):
        capturer(self.contrat.reviser, "Révisé")
        self.assertEqual(
            self.contrat.etats_passes,
            [(INSTANT, {"numero": 1, "libelle": "Initial"})],
        )

    def test_plusieurs_modifications_dans_l_ordre(self):
        capturer(self.contrat.reviser, "V2")
        capturer(self.contrat.reviser, "V3")
        libelles = [etat["libelle"] for _, etat in self.contrat.etats_passes]
        self.assertEqual(libelles, ["Initial", "V2"])

    def test_historique_vide_au_depart(self):
        self.assertEqual(self.contrat.etats_passes, [])

    def test_historique_retourne_une_copie(self):
        capturer(self.contrat.reviser, "V2")
        self.contrat.etats_passes.clear()
        self.assertEqual(len(self.contrat.etats_passes), 1)

    def test_aller_retour_json(self):
        copie = Contrat.depuis_json(self.contrat.vers_json())
        self.assertIsInstance(copie, Contrat)
        self.assertEqual(vars(copie), vars(self.contrat))

    def test_depuis_json_conserve_les_accents(self):
        contrat = Contrat.depuis_json('{"numero": 2, "libelle": "Résiliation"}')
        self.assertEqual(contrat.libelle, "Résiliation")

    def test_depuis_json_invalide(self):
        for texte in ("pas du json", "", "[1, 2]", "null"):
            with self.subTest(texte=texte):
                with self.assertRaises(ValueError):
                    Contrat.depuis_json(texte)

    def test_depuis_json_champs_manquants_ou_en_trop(self):
        for texte in ('{"numero": 2}', '{"numero": 2, "libelle": "x", "extra": 1}'):
            with self.subTest(texte=texte):
                with self.assertRaises(TypeError):
                    Contrat.depuis_json(texte)


class TestMixinsIsoles(BaseTest):
    def test_historisable_copie_en_profondeur(self):
        class Panier(Historisable):
            def __init__(self):
                self.articles = ["stylo"]

        panier = Panier()
        panier.memoriser_etat()
        panier.articles.append("cahier")
        self.assertEqual(panier.etats_passes[0][1], {"articles": ["stylo"]})

    def test_journalisable_seul(self):
        class Service(Journalisable):
            pass

        self.assertEqual(
            capturer(Service().tracer, "démarrage"),
            "[Journal] 2025-06-17 14:40:12.543210: démarrage\n",
        )

    def test_mixins_sans_hierarchie(self):
        self.assertEqual(
            Contrat.__bases__, (Serializable, Historisable, Journalisable)
        )
        self.assertFalse(issubclass(Serializable, Journalisable))

    def test_etat_interne_non_expose_dans_vars(self):
        contrat = Contrat(1, "x")
        capturer(contrat.reviser, "y")
        self.assertEqual(
            [nom for nom in vars(contrat) if not nom.startswith("_")],
            ["numero", "libelle"],
        )


class TestCommande(BaseTest):
    def setUp(self):
        super().setUp()
        self.commande = Commande(7, "Sara", 120.5)

    def test_json(self):
        self.assertEqual(
            self.commande.vers_json(),
            '{"numero": 7, "client": "Sara", "montant": 120.5}',
        )

    def test_csv(self):
        self.assertEqual(self.commande.vers_csv(), "numero,client,montant\n7,Sara,120.5\n")

    def test_csv_echappe_les_virgules(self):
        commande = Commande(8, "Dupont, Sara", 10)
        self.assertEqual(commande.vers_csv(), 'numero,client,montant\n8,"Dupont, Sara",10\n')

    def test_journal(self):
        self.assertEqual(
            capturer(self.commande.regler),
            "[Journal] 2025-06-17 14:40:12.543210: Règlement de la commande 7\n",
        )

    def test_compose_seulement_ce_dont_elle_a_besoin(self):
        self.assertFalse(hasattr(Commande, "memoriser_etat"))
        self.assertTrue(issubclass(Commande, ExportableCsv))


if __name__ == "__main__":
    unittest.main(verbosity=2)