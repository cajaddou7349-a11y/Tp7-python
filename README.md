# TP Mixins en Python

Trois exercices pour composer des comportements transversaux (horodatage, validation, historique, journalisation, sérialisation) avec des **mixins**, sans hiérarchie de classes : une classe métier est construite en assemblant de petites classes à responsabilité unique.

## Contenu

| Fichier | Description |
|---|---|
| `exercice1_document.py` | `Horodatable`, `Validable` (abstrait), `Serializable`, `Historisable` et `Document` |
| `test_exercice1.py` | Tests de l'exercice 1 |
| `exercice2_contrat.py` | `Serializable`, `Historisable`, `Journalisable`, `ExportableCsv`, `Contrat` et `Commande` |
| `test_exercice2.py` | Tests de l'exercice 2 |
| `exercice3_tache.py` | `ValidationMixin`, `HistoriqueMixin`, `JournalisationMixin` et `Tache` |
| `test_exercice3.py` | Tests de l'exercice 3 |

## Prérequis

- Python 3.8 ou plus récent
- Aucune bibliothèque externe

## Exécution

```bash
python exercice1_document.py
python exercice2_contrat.py
python exercice3_tache.py
```

## Tests

Tous les tests (58) :

```bash
python -m unittest -v
```

Un seul exercice :

```bash
python -m unittest -v test_exercice3
```

Les tests remplacent l'horloge (`_maintenant`) par une date fixe : les affichages avec horodatage sont donc comparés exactement.

## Principes appliqués

- **Aucune hiérarchie entre mixins** : chaque mixin est indépendant des autres, et les tests vérifient qu'on peut l'utiliser seul sur une autre classe.
- **Pas de `__init__` dans les mixins** : l'état interne (historique, journal) est créé à la demande dans un attribut privé (`_etats`, `_versions`, `_actions`). On évite ainsi d'avoir à appeler explicitement `Historisable.__init__(self)` et de se préoccuper de l'ordre d'initialisation.
- **Attributs privés exclus de la sérialisation** : `vers_json`, `vers_csv` et `memoriser_etat` ne prennent que les attributs publics (ceux qui ne commencent pas par `_`).
- **Les historiques retournés sont des copies** : modifier la liste obtenue ne touche pas l'historique réel.

## Exercice 1 : Document

```
Horodatable ─┐
Validable ───┤
Serializable ┼──> Document (intitule, corps)
Historisable ┘
```

- `Horodatable.marquer_instant()` affiche une trace datée.
- `Validable` est une classe abstraite (`abc.ABC`) : la classe qui l'utilise doit implémenter `champs_requis()`, et `controler()` refuse les champs `None` ou composés d'espaces.
- `Serializable.vers_json()` et `Historisable` (mémorisation des actions) correspondent aux extensions proposées.

Sortie de `Document("Rapport", "Contenu important").enregistrer()` :

```
[LOG] Action à 2025-06-17 14:30:12.123456
Validation OK
Document 'Rapport' sauvegardé.
```

## Exercice 2 : Contrat

```
Serializable ──┐
Historisable ──┼──> Contrat (numero, libelle)
Journalisable ─┘

Serializable ──┐
Journalisable ─┼──> Commande (numero, client, montant)
ExportableCsv ─┘
```

- `Contrat.reviser()` trace l'opération, mémorise l'état **avant** modification, puis applique le changement.
- `Commande` montre la réutilisation des mêmes mixins sur une autre classe, avec seulement ceux dont elle a besoin.
- `ExportableCsv.vers_csv()` correspond à l'extension « export CSV ».

Sortie attendue :

```
[Journal] 2025-06-17 14:40:12.543210: Modification du contrat 1
{"numero": 1, "libelle": "Révisé"}
```

## Exercice 3 : Tache

```
ValidationMixin ────┐
HistoriqueMixin ────┼──> Tache (intitule, detail, cree_le)
JournalisationMixin ┘
```

- **Validation permanente** : `ValidationMixin` surveille `__setattr__`. L'intitulé est contrôlé à la création **et** à chaque modification ultérieure ; une valeur invalide est refusée et l'ancienne est conservée.
- **Historique** : `actualiser(nouveau_detail)` archive l'ancienne description avant de la remplacer (copie via le module `copy`). Une mise à jour identique à la valeur actuelle n'est pas archivée.
- **Journalisation** : création et mise à jour sont tracées avec `datetime.datetime.now()`.
- `montrer_versions()` affiche les versions antérieures, de la plus ancienne à la plus récente.

## Corrections apportées par rapport à l'énoncé

1. **Exercice 2, le code de l'énoncé plante** : `to_json()` sérialise `self.__dict__`, qui contient l'historique, donc des objets `datetime` que `json` ne sait pas convertir (`TypeError`). Ici, l'historique est un attribut privé non sérialisé, ce qui donne bien la sortie annoncée `{"numero": 1, "libelle": "Révisé"}`.
2. **Exercice 2, accents** : `json.dumps` produit `R\u00e9vis\u00e9` par défaut ; `ensure_ascii=False` est utilisé pour obtenir `Révisé`.
3. **Exercice 1, `Validable`** : l'énoncé teste en dur un attribut `titre` ; la version abstraite laisse chaque classe déclarer ses champs obligatoires. Elle refuse aussi les chaînes d'espaces.
4. **Exercice 3, nom de la classe** : `Tâche` est écrit `Tache` (sans accent) pour rester portable dans les noms de fichiers et d'identifiants.

## Correspondance des noms avec l'énoncé

Les noms de classes sont ceux de l'énoncé (hors `Tâche`). Le reste est renommé.

| Énoncé | Solution |
|---|---|
| `horodatage()` | `marquer_instant()` |
| `valider()` | `controler()` (+ `champs_requis()`) |
| `titre`, `contenu` (document) | `intitule`, `corps` |
| `sauvegarder()` | `enregistrer()` |
| `to_json()`, `from_json()` | `vers_json()`, `depuis_json()` |
| `historique`, `enregistrer_etat()` | `etats_passes`, `memoriser_etat()` |
| `journaliser(message)` | `tracer(message)` |
| `id`, `description` (contrat) | `numero`, `libelle` |
| `modifier()` | `reviser()` |
| `titre`, `description`, date de création (tâche) | `intitule`, `detail`, `cree_le` |
| `mettre_a_jour()` | `actualiser()` |
| `afficher_historique()` | `montrer_versions()` |
| (mixin historique) | `archiver()`, `versions_anterieures` |
| (mixin validation) | `verifier()`, `champs_obligatoires` |

## Structure du projet

```
.
├── README.md
├── exercice1_document.py
├── test_exercice1.py
├── exercice2_contrat.py
├── test_exercice2.py
├── exercice3_tache.py
└── test_exercice3.py
```
        
