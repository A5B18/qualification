"""
Verrous sur la banque de questions de démonstration.

La banque est engendrée par des moules : une faute dans un moule ne se voit
pas en relisant le code, elle se voit sur mille énoncés. Ces tests tiennent ce
qu'une relecture ne peut pas tenir — le volume, la couverture des trois
parties (RG4), la corrigibilité de chaque question, et l'absence de tournures
fautives dues à l'assemblage.
"""

import re

from django.test import SimpleTestCase

from apps.evaluations import banque_demo
from apps.evaluations.models import TypeQuestion

#: Volume demandé par l'unité. La marge au-dessus du millier est voulue : une
#: question retirée ne doit pas faire passer la banque sous le seuil.
VOLUME_ATTENDU = 1000

#: Format d'une évaluation : cent questions, réparties sur les trois parties.
#: Chaque partie doit donc en fournir au moins le tiers arrondi au-dessus.
QUESTIONS_PAR_EVALUATION = 100


class TestVolumeEtCouverture(SimpleTestCase):
    """RG4 — les trois parties doivent être servies, et largement."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.banque = banque_demo.construire()

    def test_la_banque_depasse_le_millier(self):
        self.assertGreaterEqual(
            len(self.banque), VOLUME_ATTENDU,
            f"La banque ne compte que {len(self.banque)} questions.",
        )

    def test_les_trois_parties_sont_servies(self):
        repartition = banque_demo.repartition(self.banque)
        self.assertEqual(
            set(repartition), set(TypeQuestion.values),
            "Une partie de l'évaluation d'essai n'est pas représentée (RG4).",
        )

    def test_chaque_partie_couvre_une_evaluation_entiere(self):
        """
        Le tirage d'essai répartit le nombre demandé entre les trois parties.
        Chacune doit donc pouvoir fournir sa part sans épuiser la banque — on
        exige le double, pour que deux évaluations successives ne tirent pas
        exactement les mêmes questions.
        """
        minimum = 2 * -(-QUESTIONS_PAR_EVALUATION // len(TypeQuestion.values))
        for partie, nombre in banque_demo.repartition(self.banque).items():
            with self.subTest(partie=partie):
                self.assertGreaterEqual(
                    nombre, minimum,
                    f"La partie « {partie} » ne compte que {nombre} questions.",
                )

    def test_aucun_enonce_n_est_repete(self):
        enonces = [enonce for _t, _d, enonce, _p in self.banque]
        self.assertEqual(
            len(enonces), len(set(enonces)),
            "Deux questions actives portent le même énoncé : l'agent la "
            "verrait deux fois dans le même tirage.",
        )


class TestCorrigibilite(SimpleTestCase):
    """UC13 — une question a au moins deux propositions, dont une correcte."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.banque = banque_demo.construire()

    def test_chaque_question_a_une_seule_bonne_reponse(self):
        fautives = [
            enonce for _t, _d, enonce, propositions in self.banque
            if sum(1 for _texte, correcte in propositions if correcte) != 1
        ]
        self.assertEqual(fautives, [], f"{len(fautives)} question(s) mal formées.")

    def test_chaque_question_a_au_moins_deux_propositions(self):
        fautives = [
            enonce for _t, _d, enonce, propositions in self.banque
            if len(propositions) < 2
        ]
        self.assertEqual(fautives, [])

    def test_aucune_proposition_n_est_repetee_dans_une_question(self):
        fautives = [
            enonce for _t, _d, enonce, propositions in self.banque
            if len({texte for texte, _c in propositions}) != len(propositions)
        ]
        self.assertEqual(
            fautives, [],
            "Une question propose deux fois le même texte : elle n'est plus "
            "corrigeable sans ambiguïté.",
        )

    def test_la_difficulte_respecte_rg11(self):
        hors_plage = [
            (enonce, difficulte) for _t, difficulte, enonce, _p in self.banque
            if not 1 <= difficulte <= 5
        ]
        self.assertEqual(hors_plage, [], "RG11 — la difficulté va de 1 à 5.")


class TestLangue(SimpleTestCase):
    """
    Les énoncés sont assemblés à partir de morceaux : sans contrôle, les
    moules produisent « de le routeur », « Lorsque une liaison » ou « Le mtbf ».
    """

    #: Fautes d'assemblage, et seulement elles : ce n'est pas un correcteur
    #: orthographique. « de le réduire » est exclu, « le » y étant pronom.
    FAUTES = [
        (re.compile(r'\bde (le routeur|les |un |une |a[a-z]|e[a-z]|i[a-z]|o[a-z]|u[a-z]|é[a-z])'),
         'préposition « de » non contractée ou non élidée'),
        (re.compile(r'\bà (le |les )'), 'préposition « à » non contractée'),
        (re.compile(r'\b[Qq]ue (un|une|a[a-z]|e[a-z]|i[a-z]|o[a-z]|u[a-z]|é[a-z])'),
         '« que » non élidé'),
        (re.compile(r'\b[Ll]orsque (un|une|a[a-z]|e[a-z]|i[a-z]|o[a-z]|u[a-z]|é[a-z])'),
         '« lorsque » non élidé'),
        (re.compile(r'  +'), 'double espace'),
    ]

    def test_les_enonces_et_propositions_sont_bien_assembles(self):
        releves = []
        for _type, _difficulte, enonce, propositions in banque_demo.construire():
            for texte in [enonce] + [texte for texte, _c in propositions]:
                for motif, libelle in self.FAUTES:
                    if motif.search(texte):
                        releves.append(f'{libelle} : {texte}')
                        break
        self.assertEqual(
            releves[:5], [],
            f'{len(releves)} texte(s) mal assemblé(s).',
        )


class TestAucunRepereInterne(SimpleTestCase):
    """
    Les repères du dossier de conception — RG1, UC14, DS08, ENF5 — ne sont
    affichés nulle part dans l'application. Les évoquer dans une question
    reviendrait à mesurer la mémoire d'une numérotation interne, que l'agent
    n'a aucun moyen de connaître.
    """

    REPERE = re.compile(r'(?:RG|UC|DS|ENF|EF)\d+')

    def test_aucune_question_ne_cite_un_repere_du_dossier(self):
        releves = []
        for _type, _difficulte, enonce, propositions in banque_demo.construire():
            for texte in [enonce] + [t for t, _c in propositions]:
                trouve = self.REPERE.search(texte)
                if trouve:
                    releves.append(f'{trouve.group(0)} : {texte}')
        self.assertEqual(
            releves[:5], [],
            f'{len(releves)} texte(s) citent un repère interne.',
        )


class TestDeterminisme(SimpleTestCase):
    """
    Deux exécutions rendent la même banque : sans cela, une capture d'écran du
    mémoire ne serait pas reproductible d'un semis à l'autre.
    """

    def test_deux_constructions_donnent_le_meme_resultat(self):
        self.assertEqual(banque_demo.construire(), banque_demo.construire())
