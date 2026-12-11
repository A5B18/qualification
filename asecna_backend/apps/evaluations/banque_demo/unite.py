"""
Partie « Unité d'affectation » de la banque de démonstration.

Elle porte sur le **service MIRE** et ses unités, telles que l'application les
enregistre : CNS, ELB, QIP et RSI/MTO — plus le travail quotidien de l'unité
QIP, qui est le sujet du dossier : carnet ARCEP, période d'essai, mentorat,
documents, cours et maintien de qualification.

Les libellés des unités sont ceux de la table `comptes_unite` ; les règles
citées sont celles du dossier de conception. Les énoncés ne nomment aucun
agent : le jeu de démonstration doit rester présentable dans un mémoire.
"""

from ._commun import au, colonne, de_, du, lorsque, majuscule, qcm, vrai_faux

UNITE = 'unite'


# =============================================================================
# 1. Les unités du service MIRE
# =============================================================================

# (code, sigle développé, domaine)
UNITES_MIRE = [
    ("MIRE-CNS", "CNS (Communication, Navigation, Surveillance)",
     "les moyens de communication, de radionavigation et de surveillance"),
    ("MIRE-ELB", "ELB (Énergie et Balisage)",
     "l'alimentation électrique des installations et le balisage lumineux"),
    ("MIRE-QIP", "QIP (Qualification et Intégration du Personnel)",
     "la qualification des agents et leur intégration dans le service"),
    ("MIRE-RSI-MTO", "RSI/MTO (Réseaux et Systèmes d'Information / Météorologie)",
     "les réseaux, les systèmes d'information et les moyens météorologiques"),
]

# (unité concernée, équipement suivi)
EQUIPEMENTS_PAR_UNITE = [
    ("CNS", "l'émetteur VHF air-sol"),
    ("CNS", "le VOR et son DME associé"),
    ("CNS", "le radar secondaire"),
    ("CNS", "l'ILS de la piste"),
    ("ELB", "le groupe électrogène de secours"),
    ("ELB", "l'onduleur de la salle technique"),
    ("ELB", "le balisage lumineux de la piste"),
    ("ELB", "le tableau général basse tension"),
    ("RSI/MTO", "le serveur de messagerie aéronautique"),
    ("RSI/MTO", "la station d'observation météorologique automatique"),
    ("RSI/MTO", "le réseau local de la salle technique"),
    ("RSI/MTO", "la station VSAT"),
    ("CNS", "l'enregistreur réglementaire des communications"),
    ("CNS", "le NDB de la trouée d'approche"),
    ("CNS", "la station HF du centre de contrôle"),
    ("CNS", "l'antenne et sa ligne de transmission"),
    ("ELB", "l'inverseur de source normal-secours"),
    ("ELB", "le parc de batteries de la salle technique"),
    ("ELB", "le PAPI de la piste"),
    ("ELB", "la prise de terre des installations"),
    ("RSI/MTO", "le serveur de traitement des plans de vol"),
    ("RSI/MTO", "le célomètre de l'aérodrome"),
    ("RSI/MTO", "le transmissomètre de piste"),
    ("RSI/MTO", "la sauvegarde des serveurs du centre"),
]


def _unites() -> list:
    questions = []

    sigles = colonne(UNITES_MIRE, 1)
    domaines = colonne(UNITES_MIRE, 2)
    codes = colonne(UNITES_MIRE, 0)
    for code, sigle, domaine in UNITES_MIRE:
        questions.append(qcm(
            UNITE, 2,
            f"Que recouvre le sigle de l'unité {code} ?",
            sigle, sigles, maximum=3,
        ))
        questions.append(qcm(
            UNITE, 2,
            f"Quel domaine l'unité {code} couvre-t-elle ?",
            majuscule(domaine), [majuscule(autre) for autre in domaines], maximum=3,
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Quelle unité du service MIRE couvre {domaine} ?",
            code, codes, maximum=3,
        ))

    unites_courtes = sorted({u for u, _e in EQUIPEMENTS_PAR_UNITE})
    for unite_concernee, equipement in EQUIPEMENTS_PAR_UNITE:
        questions.append(qcm(
            UNITE, 3,
            f"Quelle unité du service MIRE entretient {equipement} ?",
            unite_concernee, unites_courtes, maximum=3,
        ))

    questions += [
        qcm(UNITE, 1, "Combien d'unités le service MIRE compte-t-il dans l'application ?",
            "Quatre", ["Deux", "Trois", "Six"]),
        vrai_faux(UNITE, 2,
                  "L'unité QIP a la charge de la qualification et de "
                  "l'intégration du personnel."),
        vrai_faux(UNITE, 2,
                  "L'unité ELB s'occupe des réseaux informatiques.", vrai=False),
        vrai_faux(UNITE, 3,
                  "Un agent est rattaché à une seule unité à la fois."),
        qcm(UNITE, 3, "Pourquoi l'application rattache-t-elle chaque agent à une unité ?",
            "Parce que l'encadrement ne voit que les agents de sa propre unité",
            ["Parce que le mot de passe dépend de l'unité",
             "Parce que chaque unité a sa propre base de données",
             "Parce que l'unité détermine le montant de la prime"]),
    ]
    return questions


# =============================================================================
# 2. Le carnet ARCEP
# =============================================================================

def _carnet() -> list:
    return [
        qcm(UNITE, 1, "Quel registre l'agent de l'unité QIP tient-il au quotidien ?",
            "Le carnet ARCEP", ["Le registre des vols",
                                "Le cahier de quart météo",
                                "Le journal des connexions"]),
        qcm(UNITE, 2, "Qui tient le carnet ARCEP ?",
            "L'agent lui-même", ["Le chef d'unité", "Le mentor", "L'instructeur"]),
        qcm(UNITE, 2, "Qui vise le carnet ARCEP ?",
            "Le chef d'unité", ["L'agent lui-même", "L'évaluateur",
                                "Le responsable de la formation"]),
        qcm(UNITE, 3, "Que consigne-t-on dans le carnet ARCEP ?",
            "La date, la nature et la durée de chaque activité, avec sa description",
            ["Les horaires d'arrivée et de départ de l'agent",
             "Les notes obtenues aux évaluations",
             "Les congés pris dans l'année"]),
        qcm(UNITE, 4, "Que devient un carnet déjà visé dans lequel l'agent consigne une nouvelle activité ?",
            "Il repasse à l'état « non validé » et revient au visa du chef d'unité",
            ["Il reste validé, la nouvelle activité étant ajoutée au visa précédent",
             "Il est clos et un second carnet est ouvert",
             "La nouvelle activité est refusée tant que le carnet est visé"]),
        qcm(UNITE, 3, "Qui doit viser de nouveau un carnet complété après son visa ?",
            "Le chef d'unité", ["L'agent lui-même", "L'évaluateur",
                                "Le responsable de la formation"]),
        vrai_faux(UNITE, 2,
                  "Le carnet ARCEP d'un agent peut être téléchargé une fois visé."),
        vrai_faux(UNITE, 3,
                  "Un agent peut consulter le carnet ARCEP d'un collègue de son "
                  "unité.", vrai=False),
        vrai_faux(UNITE, 2,
                  "La durée d'une activité consignée s'exprime en heures."),
        vrai_faux(UNITE, 3,
                  "Un carnet sans aucune activité est présenté au visa du chef "
                  "d'unité.", vrai=False),
        qcm(UNITE, 2, "Pourquoi le carnet est-il visé par l'encadrement ?",
            "Parce que le visa atteste que l'encadrement a pris connaissance des activités consignées",
            ["Parce que l'agent n'a pas le droit d'écrire seul dans un registre",
             "Parce que le visa remplace l'évaluation de fin d'essai",
             "Parce que la loi interdit un registre non contresigné"]),
    ]


# =============================================================================
# 3. La période d'essai et le mentorat
# =============================================================================

def _parcours() -> list:
    return [
        qcm(UNITE, 1, "Combien de temps dure la période d'essai d'un agent ?",
            "Trois mois", ["Un mois", "Six mois", "Un an"]),
        qcm(UNITE, 2, "Combien de fois la période d'essai peut-elle être renouvelée ?",
            "Une seule fois", ["Aucune", "Deux fois", "Autant que nécessaire"]),
        qcm(UNITE, 3, "Comment la date de fin de la période d'essai est-elle obtenue ?",
            "Elle est calculée à partir de la date de début, trois mois plus tard",
            ["Elle est saisie librement par le chef d'unité",
             "Elle est fixée par le représentant de l'ASECNA",
             "Elle correspond à la fin de l'année civile"]),
        qcm(UNITE, 2, "Qui ouvre la période d'essai d'un agent ?",
            "Le chef d'unité", ["L'agent lui-même", "Le mentor", "L'instructeur"]),
        qcm(UNITE, 3, "Quelles issues une période d'essai peut-elle connaître ?",
            "Concluante, non concluante, ou contrat rompu",
            ["Réussie ou ajournée seulement",
             "Validée ou annulée seulement",
             "Favorable, réservée ou différée"]),
        qcm(UNITE, 2, "Qui affecte un mentor à un agent ?",
            "Le chef d'unité", ["L'agent lui-même", "L'évaluateur",
                                "Le responsable de la formation"]),
        qcm(UNITE, 3, "Combien de mentorés un mentor suit-il à la fois ?",
            "Un seul", ["Deux", "Trois", "Autant que l'unité en compte"]),
        qcm(UNITE, 3, "Combien de mentorats un agent peut-il avoir en cours ?",
            "Un seul", ["Deux", "Un par domaine technique", "Aucune limite"]),
        qcm(UNITE, 2, "À partir de quelle note le mentorat est-il réussi ?",
            "70 sur 100", ["50 sur 100", "60 sur 100", "75 sur 100"]),
        qcm(UNITE, 3, "Que produit la fin d'un mentorat ?",
            "Un rapport de fin de mentorat, soumis à validation",
            ["Une attestation délivrée directement à l'agent",
             "Une inscription automatique à l'EAMAC",
             "Un relevé de notes trimestriel"]),
        qcm(UNITE, 4, "Que contient le rapport de fin de période d'essai ?",
            "Les dates, les renouvellements, la note, et les avis du chef d'unité et du mentor",
            ["La liste des congés pris par l'agent",
             "Le détail de la rémunération de l'agent",
             "Les relevés d'activité des équipements"]),
        vrai_faux(UNITE, 2,
                  "L'évaluation de fin de période d'essai est lancée avant le "
                  "terme de la période."),
        vrai_faux(UNITE, 3,
                  "Un agent peut être son propre mentor.", vrai=False),
        vrai_faux(UNITE, 2,
                  "Le mentor donne une note et une appréciation à la fin du "
                  "mentorat."),
        vrai_faux(UNITE, 3,
                  "Le mentorat se poursuit après la période d'essai lorsque "
                  "l'encadrement l'estime utile."),
    ]


# =============================================================================
# 4. Documents, cours et qualification
# =============================================================================

# (document, ce qu'il atteste)
DOCUMENTS = [
    ("le rapport de période d'essai", "le déroulement et l'issue de la période d'essai d'un agent"),
    ("le rapport de fin de mentorat", "le déroulement et le résultat d'un mentorat"),
    ("le bordereau d'envoi", "la transmission d'un dossier de formation au représentant de l'ASECNA"),
    ("le carnet ARCEP", "les activités consignées par l'agent et visées par son chef d'unité"),
]

# (statut, signification)
STATUTS_DOCUMENT = [
    ("en attente", "le document est produit et attend la décision de l'approbateur"),
    ("validé", "le document est approuvé et devient téléchargeable"),
    ("rejeté", "le document est refusé, avec un motif, et n'est pas téléchargeable"),
]


def _documents_et_cours() -> list:
    questions = []

    attestations = colonne(DOCUMENTS, 1)
    titres = colonne(DOCUMENTS, 0)
    for document, atteste in DOCUMENTS:
        questions.append(qcm(
            UNITE, 3,
            f"Qu'atteste {document} ?",
            majuscule(atteste), [majuscule(a) for a in attestations], maximum=3,
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Quel document rend compte {du(atteste)} ?",
            majuscule(document), [majuscule(t) for t in titres], maximum=3,
        ))

    significations = colonne(STATUTS_DOCUMENT, 1)
    statuts = colonne(STATUTS_DOCUMENT, 0)
    for statut, signification in STATUTS_DOCUMENT:
        questions.append(qcm(
            UNITE, 2,
            f"Que signifie le statut « {statut} » d'un document ?",
            majuscule(signification),
            [majuscule(s) for s in significations], maximum=2,
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Quel statut porte un document dont {signification} ?",
            majuscule(statut), [majuscule(s) for s in statuts], maximum=2,
        ))

    questions += [
        qcm(UNITE, 2, "Qui valide ou rejette un document produit ?",
            "Le chef d'unité ou le responsable",
            ["L'agent concerné", "L'instructeur", "Le mentor"]),
        qcm(UNITE, 3, "Que faut-il obligatoirement fournir pour rejeter un document ?",
            "Un motif", ["Une signature manuscrite",
                         "Un second avis", "Une date de nouvelle production"]),
        qcm(UNITE, 3, "Que devient un document rejeté ?",
            "Il n'est pas corrigé : après correction des données source, un nouveau document est produit",
            ["Il est modifié directement par l'approbateur",
             "Il est validé automatiquement au bout d'un délai",
             "Il est supprimé avec les données qui l'ont produit"]),
        qcm(UNITE, 2, "Qui dépose les supports de cours ?",
            "L'instructeur", ["L'agent", "Le chef d'unité", "Le mentor"]),
        qcm(UNITE, 3, "Comment les supports de cours sont-ils présentés aux agents ?",
            "Regroupés par thème", ["Classés par agent",
                                    "Triés par taille de fichier",
                                    "Rangés par ordre alphabétique d'instructeur"]),
        qcm(UNITE, 3, "Quelle différence y a-t-il entre un support publié et un brouillon ?",
            "Le brouillon n'est pas visible des agents, le support publié l'est",
            ["Le brouillon n'a pas de fichier joint",
             "Le brouillon est réservé au chef d'unité",
             "Le brouillon s'efface au bout d'un mois"]),
        qcm(UNITE, 3, "Quels types de formation l'application distingue-t-elle ?",
            "La pré-qualification, le stage qualifiant, le stage non qualifiant et la formation de maintien",
            ["La formation initiale et la formation continue seulement",
             "Le stage, le séminaire et l'atelier",
             "La théorie, la pratique et l'examen"]),
        qcm(UNITE, 4, "Qu'est-ce qui déclenche l'échéance de maintien de qualification ?",
            "La date d'obtention de la qualification, à laquelle s'ajoutent deux ans",
            ["La date d'embauche de l'agent",
             "La fin de la période d'essai",
             "Le dernier visa du carnet ARCEP"]),
        qcm(UNITE, 3, "Que se passe-t-il quand une échéance de maintien approche ?",
            "L'échéance est signalée à l'encadrement, qui programme la formation de maintien",
            ["La qualification est retirée immédiatement",
             "L'agent est retiré du service sans préavis",
             "Un nouveau mentorat est ouvert d'office"]),
        vrai_faux(UNITE, 2,
                  "Un document validé comporte un espace de signature, car il "
                  "est imprimé puis signé à la main."),
        vrai_faux(UNITE, 3,
                  "Un fichier de plus de 5 Mo est accepté s'il s'agit d'un "
                  "support de cours.", vrai=False),
        vrai_faux(UNITE, 2,
                  "Un agent dépose lui-même les pièces de son dossier."),
        vrai_faux(UNITE, 3,
                  "Le bordereau d'envoi accompagne le dossier transmis au "
                  "représentant de l'ASECNA, qui n'utilise pas l'application."),
        vrai_faux(UNITE, 4,
                  "Un stage qualifiant dont le résultat n'est pas encore "
                  "enregistré peut donner lieu à un bordereau d'envoi.",
                  vrai=False),
    ]
    return questions


# =============================================================================
# 5. Évaluations, vues depuis l'unité
# =============================================================================

def _evaluations() -> list:
    return [
        qcm(UNITE, 2, "Qui conçoit les évaluations ?",
            "L'évaluateur", ["Le chef d'unité", "L'instructeur", "L'agent"]),
        qcm(UNITE, 3, "Comment les questions d'une évaluation sont-elles choisies ?",
            "Elles sont tirées au sort dans la banque, sans remise",
            ["Elles sont saisies une à une par l'évaluateur au moment de la composition",
             "Elles sont reprises de l'évaluation précédente",
             "Elles sont fournies par l'EAMAC"]),
        qcm(UNITE, 3, "Que vérifie l'évaluateur avant de valider une correction ?",
            "La note provisoire calculée, qu'il peut ajuster avant de la rendre définitive",
            ["La présence de l'agent à son poste",
             "La signature du chef d'unité",
             "Le visa du carnet ARCEP"]),
        qcm(UNITE, 4, "Que se passe-t-il à l'heure de fermeture d'une évaluation en cours de composition ?",
            "La copie est soumise automatiquement avec les réponses enregistrées",
            ["La copie est annulée et l'agent recompose plus tard",
             "L'agent dispose d'un délai supplémentaire",
             "La copie reste en cours jusqu'à ce que l'agent la rende"]),
        qcm(UNITE, 3, "Quels statuts une copie peut-elle porter ?",
            "En cours, soumise, corrigée, puis validée",
            ["Ouverte, fermée, archivée",
             "Brouillon, publiée, close",
             "Reçue, lue, classée"]),
        vrai_faux(UNITE, 2,
                  "Une évaluation ne peut être composée qu'entre son heure "
                  "d'ouverture et son heure de fermeture."),
        vrai_faux(UNITE, 2,
                  "Un agent qui a déjà rendu sa copie peut recommencer "
                  "l'évaluation.", vrai=False),
        vrai_faux(UNITE, 3,
                  "La note d'une copie corrigée est visible de l'agent avant "
                  "la validation de la correction.", vrai=False),
        vrai_faux(UNITE, 3,
                  "Une même question ne peut pas figurer deux fois dans la "
                  "même évaluation."),
        vrai_faux(UNITE, 4,
                  "L'approbateur peut donner un avis sur une correction."),
    ]


# =============================================================================
# 6. Qui fait quoi, et où
#
# Un agent nouvellement affecté doit savoir à qui s'adresser et sur quel
# écran l'opération se fait : c'est la part la plus concrète de la
# connaissance de l'unité.
# =============================================================================

# (opération, acteur)
QUI_FAIT_QUOI = [
    ("ouvrir une période d'essai", "le chef d'unité"),
    ("renouveler une période d'essai", "le chef d'unité"),
    ("affecter un mentor", "le chef d'unité"),
    ("viser un carnet ARCEP", "le chef d'unité"),
    ("consigner une activité au carnet", "l'agent"),
    ("déposer les pièces de son dossier", "l'agent"),
    ("composer une évaluation", "l'agent"),
    ("noter un mentorat", "le mentor"),
    ("déposer un support de cours", "l'instructeur"),
    ("tenir la banque de questions", "l'évaluateur"),
    ("générer une évaluation", "l'évaluateur"),
    ("corriger une copie", "l'évaluateur"),
    ("créer un compte d'agent", "l'administrateur"),
    ("attribuer les rôles d'un compte", "l'administrateur"),
    ("consulter le journal des connexions", "l'administrateur"),
]

# (écran, ce qu'on y fait)
ECRANS = [
    ("« Mon carnet ARCEP »", "consigner et relire ses propres activités"),
    ("« Carnets à viser »", "parcourir les carnets de l'unité et les viser"),
    ("« Mes évaluations »", "voir les évaluations ouvertes et les composer"),
    ("« Mes notes »", "lire les notes des copies dont la correction est validée"),
    ("« Corrections »", "corriger les copies soumises et valider les notes"),
    ("« Banque de questions »", "créer, modifier et désactiver les questions"),
    ("« Générer une évaluation »", "tirer les questions et ouvrir un créneau"),
    ("« Périodes d'essai »", "ouvrir, renouveler et clore les périodes d'essai"),
    ("« Affecter un mentor »", "rattacher un mentoré à un mentor"),
    ("« Mes mentorés »", "suivre et évaluer son mentoré"),
    ("« Formations et stages »", "enregistrer les formations suivies par les agents"),
    ("« Échéances de maintien »", "repérer les qualifications dont le maintien approche"),
    ("« Produire un document »", "engendrer un rapport ou un bordereau"),
    ("« Documents à valider »", "approuver ou rejeter un document produit"),
    ("« Mes pièces »", "déposer les pièces justificatives de son dossier"),
    ("« Comptes et dossiers »", "créer les comptes et consulter la fiche d'un agent"),
]

# (état, objet concerné)
ETATS = [
    ("« en cours »", "une période d'essai ouverte, dont le terme n'est pas atteint"),
    ("« concluante »", "une période d'essai close favorablement"),
    ("« non concluante »", "une période d'essai close défavorablement"),
    ("« contrat rompu »", "une période d'essai interrompue avant son terme"),
    ("« soumise »", "une copie rendue par l'agent, qui attend sa correction"),
    ("« corrigée »", "une copie dont la note provisoire est saisie, en attente de validation"),
    ("« validée »", "une copie dont la note est définitive et communicable"),
    ("« publié »", "un support de cours visible des agents"),
    ("« brouillon »", "un support de cours déposé mais non encore visible des agents"),
]


def _qui_fait_quoi() -> list:
    questions = []

    acteurs = sorted(set(colonne(QUI_FAIT_QUOI, 1)))
    operations = colonne(QUI_FAIT_QUOI, 0)
    for operation, acteur in QUI_FAIT_QUOI:
        questions.append(qcm(
            UNITE, 2,
            f"Qui, dans l'unité, est habilité à {operation} ?",
            majuscule(acteur), [majuscule(a) for a in acteurs],
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Parmi ces opérations, laquelle revient {au(acteur)} ?",
            majuscule(operation), [majuscule(o) for o in operations],
        ))

    activites = colonne(ECRANS, 1)
    titres = colonne(ECRANS, 0)
    for ecran, activite in ECRANS:
        questions.append(qcm(
            UNITE, 2,
            f"Que fait-on sur l'écran {ecran} ?",
            majuscule(activite), [majuscule(autre) for autre in activites],
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Sur quel écran peut-on {activite} ?",
            ecran, titres,
        ))

    objets = colonne(ETATS, 1)
    libelles = colonne(ETATS, 0)
    for etat, objet in ETATS:
        questions.append(qcm(
            UNITE, 3,
            f"Que désigne l'état {etat} ?",
            majuscule(objet), [majuscule(o) for o in objets],
        ))
        questions.append(qcm(
            UNITE, 4,
            f"Quel état porte {objet} ?",
            etat, libelles,
        ))

    questions += [
        qcm(UNITE, 2, "À qui un agent s'adresse-t-il pour faire viser son carnet ?",
            "À son chef d'unité", ["À son mentor", "À l'évaluateur",
                                   "À l'administrateur de l'application"]),
        qcm(UNITE, 3, "À qui un agent s'adresse-t-il si son compte ne lui ouvre pas le bon écran ?",
            "À l'administrateur, qui attribue les rôles",
            ["Au chef d'unité, qui modifie le menu",
             "À l'instructeur, qui publie les écrans",
             "Au mentor, qui transmet la demande"]),
        vrai_faux(UNITE, 2,
                  "Un agent dépose lui-même les activités de son carnet : "
                  "personne ne le fait à sa place."),
        vrai_faux(UNITE, 3,
                  "Le mentor valide les documents produits par l'unité.",
                  vrai=False),
        vrai_faux(UNITE, 2,
                  "L'évaluateur peut modifier la note provisoire avant de la "
                  "rendre définitive."),
    ]
    return questions


# =============================================================================
# 7. Le réflexe attendu dans l'unité
#
# Ces questions ne portent pas sur une connaissance mais sur la conduite à
# tenir : c'est ce que l'encadrement vérifie en fin de période d'essai.
# =============================================================================

# (situation, conduite à tenir)
REFLEXES = [
    ("un agent constate qu'une activité manque à son carnet",
     "la consigner sans attendre, même si le carnet a déjà été visé"),
    ("un agent ne sait pas effectuer une opération de maintenance",
     "demander à son encadrement plutôt que d'improviser"),
    ("un document produit comporte une erreur dans les données source",
     "faire corriger la donnée, puis produire un nouveau document"),
    ("une évaluation se ferme pendant la composition",
     "savoir que la copie est soumise automatiquement avec ce qui est enregistré"),
    ("un agent reçoit un courriel lui demandant son mot de passe",
     "ne pas répondre et signaler le message"),
    ("une intervention a nécessité la coupure d'une alimentation",
     "contrôler les départs puis consigner l'heure et la durée"),
    ("un agent termine son mentorat sans avoir reçu de note",
     "se rapprocher de son mentor, à qui l'évaluation revient"),
    ("un fichier à déposer dépasse cinq mégaoctets",
     "le réduire avant dépôt, la limite étant une règle de gestion"),
    ("un agent découvre un écart entre la fiche d'un agent et la réalité",
     "le signaler à l'administrateur, seul habilité à corriger la fiche"),
    ("une qualification arrive à échéance dans deux mois",
     "programmer la formation de maintien sans attendre l'échéance"),
]


def _reflexes() -> list:
    questions = []
    conduites = colonne(REFLEXES, 1)
    situations = colonne(REFLEXES, 0)
    for situation, conduite in REFLEXES:
        questions.append(qcm(
            UNITE, 3,
            f"Que convient-il de faire {lorsque(situation)} ?",
            majuscule(de_(conduite)),
            [majuscule(de_(autre)) for autre in conduites],
        ))
        questions.append(qcm(
            UNITE, 4,
            f"Dans quelle situation convient-il {de_(conduite)} ?",
            majuscule(lorsque(situation)),
            [majuscule(lorsque(autre)) for autre in situations],
        ))
    return questions


# =============================================================================
# 8. La qualification et son maintien
#
# C'est le terme du parcours que l'unité QIP conduit : l'agent qualifié, puis
# maintenu. Un agent doit savoir ce qui l'y mène et ce qui l'y garde.
# =============================================================================

# (étape, ce qu'elle apporte)
ETAPES_QUALIFICATION = [
    ("la pré-qualification",
     "préparer l'agent avant le stage qualifiant proprement dit"),
    ("le stage qualifiant",
     "conduire à la qualification lorsque son résultat est favorable"),
    ("le stage non qualifiant",
     "compléter les compétences sans ouvrir de qualification"),
    ("la formation de maintien",
     "entretenir une qualification déjà obtenue et repousser son échéance"),
]

# (notion, définition)
NOTIONS_QUALIFICATION = [
    ("la date d'obtention",
     "le jour où la qualification est acquise, à partir duquel court son échéance"),
    ("l'échéance de maintien",
     "la date à laquelle la qualification doit être entretenue, deux ans après son obtention"),
    ("l'alerte de maintien",
     "le signalement adressé à l'encadrement trois mois avant l'échéance"),
    ("le résultat du stage",
     "la mention d'admission qui ouvre, ou non, la qualification"),
]


def _qualification() -> list:
    questions = []

    apports = colonne(ETAPES_QUALIFICATION, 1)
    etapes = colonne(ETAPES_QUALIFICATION, 0)
    for etape, apport in ETAPES_QUALIFICATION:
        questions.append(qcm(
            UNITE, 3,
            f"À quoi sert {etape} ?",
            majuscule(de_(apport)), [majuscule(de_(a)) for a in apports], maximum=3,
        ))
        questions.append(qcm(
            UNITE, 3,
            f"Quelle étape du parcours permet {de_(apport)} ?",
            majuscule(etape), [majuscule(e) for e in etapes], maximum=3,
        ))

    definitions = colonne(NOTIONS_QUALIFICATION, 1)
    notions = colonne(NOTIONS_QUALIFICATION, 0)
    for notion, definition in NOTIONS_QUALIFICATION:
        questions.append(qcm(
            UNITE, 3,
            f"Que désigne {notion} ?",
            majuscule(definition), [majuscule(d) for d in definitions], maximum=3,
        ))
        questions.append(qcm(
            UNITE, 4,
            f"Comment nomme-t-on {definition} ?",
            majuscule(notion), [majuscule(n) for n in notions], maximum=3,
        ))

    questions += [
        qcm(UNITE, 2, "Qui enregistre le résultat d'un stage qualifiant ?",
            "L'évaluateur", ["L'agent lui-même", "Le mentor", "L'instructeur"]),
        qcm(UNITE, 3, "Que se passe-t-il lorsqu'un agent est admis à son stage qualifiant ?",
            "Sa qualification est créée, et son échéance de maintien calculée",
            ["Son mentorat est clos automatiquement",
             "Sa période d'essai est rouverte",
             "Son carnet ARCEP est archivé"]),
        qcm(UNITE, 3, "Combien de temps une qualification court-elle avant son maintien ?",
            "Deux ans", ["Un an", "Trois ans", "Cinq ans"]),
        qcm(UNITE, 4, "Combien de temps avant l'échéance l'alerte de maintien est-elle donnée ?",
            "Trois mois", ["Un mois", "Six mois", "Un an"]),
        qcm(UNITE, 3, "Que transmet-on au représentant de l'ASECNA à l'issue d'une formation ?",
            "Le dossier de l'agent, accompagné d'un bordereau d'envoi",
            ["Le carnet ARCEP de l'agent",
             "La copie corrigée de son évaluation",
             "Le rapport de fin de mentorat"]),
        vrai_faux(UNITE, 2,
                  "Un stage non qualifiant n'ouvre aucune qualification."),
        vrai_faux(UNITE, 3,
                  "Une qualification dont le maintien n'est pas assuré reste "
                  "valable indéfiniment.", vrai=False),
        vrai_faux(UNITE, 2,
                  "La date d'échéance du maintien se calcule, elle ne se "
                  "saisit pas."),
        vrai_faux(UNITE, 3,
                  "Un stage dont le résultat n'est pas encore enregistré "
                  "apparaît dans les stages en attente."),
    ]
    return questions


# =============================================================================
# Assemblage
# =============================================================================

def construire() -> list:
    """La partie « unité d'affectation » de la banque."""
    return (
        _unites()
        + _carnet()
        + _parcours()
        + _documents_et_cours()
        + _evaluations()
        + _qui_fait_quoi()
        + _reflexes()
        + _qualification()
    )
