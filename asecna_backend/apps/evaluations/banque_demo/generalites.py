"""
Partie « Généralités ASECNA » de la banque de démonstration.

Deux ensembles :

1. **l'institution** — création, conventions, siège, États membres, organes,
   missions, espace aérien, écoles, et le cadre de l'OACI dans lequel elle
   s'inscrit ;
2. **les règles de gestion du suivi des agents** — ce que l'application met en
   œuvre, et que tout agent de l'unité doit connaître.

Les faits institutionnels proviennent des conventions constitutives et des
documents publics de l'Agence et de l'OACI. Les règles de gestion sont celles
du dossier de conception, référencées RG1 à RG24 : c'est lui qui fait foi, et
les énoncés les citent pour que l'évaluateur puisse les vérifier.
"""

from ._commun import colonne, de_, du, lorsque, majuscule, qcm, que, vrai_faux

GENERALITES = 'generalites'


# =============================================================================
# 1. L'institution
# =============================================================================

# (question, bonne réponse, distracteurs)
INSTITUTION = [
    ("Que signifie le sigle ASECNA ?",
     "Agence pour la Sécurité de la Navigation Aérienne en Afrique et à Madagascar",
     ["Association des Services de Contrôle de la Navigation Aérienne",
      "Autorité de Surveillance et de Certification de la Navigation Aérienne",
      "Agence des Services Communs de la Navigation Aérienne"]),
    ("Quelle convention a créé l'ASECNA ?",
     "La convention de Saint-Louis du Sénégal, du 12 décembre 1959",
     ["La convention de Dakar, du 25 octobre 1974",
      "La convention de Chicago, du 7 décembre 1944",
      "La convention de Montréal, du 28 mai 1999"]),
    ("En quelle année l'ASECNA a-t-elle été créée ?",
     "1959", ["1944", "1974", "1963"]),
    ("Quelle convention a transféré le siège de l'Agence à Dakar ?",
     "La convention de Dakar, du 25 octobre 1974",
     ["La convention de Saint-Louis du Sénégal, du 12 décembre 1959",
      "La convention de Chicago, du 7 décembre 1944",
      "La convention de Libreville, du 14 avril 1980"]),
    ("Où se trouve le siège de l'ASECNA ?",
     "À Dakar, au Sénégal", ["À Niamey, au Niger", "À Paris, en France",
                             "À Brazzaville, au Congo"]),
    ("Combien d'États membres l'ASECNA compte-t-elle ?",
     "Dix-huit", ["Quinze", "Dix-sept", "Vingt-deux"]),
    ("Comment les États membres de l'ASECNA se répartissent-ils ?",
     "Dix-sept États africains et la France",
     ["Dix-huit États africains, sans aucun État européen",
      "Seize États africains, la France et le Portugal",
      "Quinze États africains et trois États européens"]),
    ("Quelle est l'étendue approximative de l'espace aérien géré par l'ASECNA ?",
     "Environ 16,1 millions de kilomètres carrés",
     ["Environ 1,6 million de kilomètres carrés",
      "Environ 160 000 kilomètres carrés",
      "Environ 50 millions de kilomètres carrés"]),
    ("Combien de régions d'information de vol (FIR) l'ASECNA gère-t-elle ?",
     "Six", ["Trois", "Dix", "Dix-huit"]),
    ("Quelle est la mission première de l'ASECNA ?",
     "Assurer la sécurité de la navigation aérienne dans l'espace aérien de ses États membres",
     ["Exploiter une compagnie aérienne régionale",
      "Construire et vendre des aéronefs",
      "Délivrer les titres de transport aux passagers"]),
    ("Quel est l'organe suprême de décision de l'ASECNA ?",
     "Le Comité des Ministres", ["Le Conseil d'administration",
                                 "La Direction générale",
                                 "L'Assemblée des représentants"]),
    ("Quel organe administre l'ASECNA entre deux sessions du Comité des Ministres ?",
     "Le Conseil d'administration", ["Le Comité des Ministres",
                                     "La Direction générale",
                                     "Le Collège des commissaires"]),
    ("Qui dirige et représente l'ASECNA au quotidien ?",
     "Le Directeur général", ["Le président du Comité des Ministres",
                              "Le président du Conseil d'administration",
                              "Le représentant de l'État du siège"]),
    ("Que signifie le sigle EAMAC ?",
     "École Africaine de la Météorologie et de l'Aviation Civile",
     ["École Aéronautique et Maritime de l'Afrique Centrale",
      "École Avancée des Métiers de l'Aviation Civile",
      "Établissement Africain de Maintenance Aéronautique Civile"]),
    ("Où se trouve l'EAMAC ?",
     "À Niamey, au Niger", ["À Dakar, au Sénégal", "À Douala, au Cameroun",
                            "À Ouagadougou, au Burkina Faso"]),
    ("Que signifie le sigle ERSI ?",
     "École Régionale de la Sécurité Incendie",
     ["École Régionale des Systèmes d'Information",
      "Établissement Régional de Sûreté et d'Inspection",
      "École Régionale de Surveillance et d'Ingénierie"]),
    ("Où se trouve l'ERSI ?",
     "À Douala, au Cameroun", ["À Niamey, au Niger", "À Dakar, au Sénégal",
                               "À Libreville, au Gabon"]),
    ("Que signifie le sigle ERNAM ?",
     "École Régionale de Navigation Aérienne et de Management",
     ["École Régionale de Navigation Aérienne et de Météorologie",
      "Établissement Régional de Navigation et de Maintenance",
      "École Régionale des Nouveaux Métiers de l'Aviation"]),
    ("Où se trouve l'ERNAM ?",
     "À Dakar, au Sénégal", ["À Niamey, au Niger", "À Douala, au Cameroun",
                             "À Abidjan, en Côte d'Ivoire"]),
    ("Combien d'écoles de formation l'ASECNA exploite-t-elle ?",
     "Trois", ["Une", "Deux", "Six"]),
    ("Que signifie le sigle OACI ?",
     "Organisation de l'Aviation Civile Internationale",
     ["Organisation Africaine de la Coopération Internationale",
      "Office de l'Aviation Civile Internationale",
      "Organisation des Aéroports et de la Circulation Internationale"]),
    ("Quelle convention a créé l'OACI ?",
     "La convention de Chicago, du 7 décembre 1944",
     ["La convention de Saint-Louis du Sénégal, du 12 décembre 1959",
      "La convention de Dakar, du 25 octobre 1974",
      "La convention de Varsovie, du 12 octobre 1929"]),
    ("Dans quelle ville l'OACI a-t-elle son siège ?",
     "À Montréal, au Canada", ["À Genève, en Suisse", "À Paris, en France",
                               "À Nairobi, au Kenya"]),
]

# (numéro, objet de l'annexe de l'OACI)
ANNEXES_OACI = [
    ("l'annexe 3", "l'assistance météorologique à la navigation aérienne internationale"),
    ("l'annexe 10", "les télécommunications aéronautiques"),
    ("l'annexe 11", "les services de la circulation aérienne"),
    ("l'annexe 14", "les aérodromes"),
    ("l'annexe 15", "les services d'information aéronautique"),
    ("l'annexe 19", "la gestion de la sécurité"),
]

# (service rendu, description)
SERVICES_ASECNA = [
    ("le contrôle de la circulation aérienne", "assurer l'écoulement sûr et ordonné du trafic"),
    ("l'information aéronautique", "publier et tenir à jour les données nécessaires aux vols"),
    ("l'assistance météorologique", "fournir aux équipages l'observation et la prévision du temps"),
    ("la recherche et le sauvetage", "coordonner les secours quand un aéronef est en difficulté"),
    ("la maintenance des installations", "garantir que les équipements au sol restent aptes au service"),
    ("la formation du personnel", "qualifier les agents et entretenir leurs compétences"),
]


def _institution() -> list:
    questions = []
    for indice, (enonce, bonne, distracteurs) in enumerate(INSTITUTION):
        # Les questions de sigle sont les plus simples, celles de date et de
        # chiffre un peu moins : la difficulté suit cette gradation.
        difficulte = 1 if indice < 5 else (2 if indice < 13 else 3)
        questions.append(qcm(GENERALITES, difficulte, enonce, bonne, distracteurs))

    objets = colonne(ANNEXES_OACI, 1)
    numeros = colonne(ANNEXES_OACI, 0)
    for annexe, objet in ANNEXES_OACI:
        questions.append(qcm(
            GENERALITES, 4,
            f"Sur quoi porte {annexe} à la convention de Chicago ?",
            f"Sur {objet}", [f"Sur {autre}" for autre in objets],
        ))
        questions.append(qcm(
            GENERALITES, 5,
            f"Quelle annexe de l'OACI traite {du(objet)} ?",
            majuscule(annexe), [majuscule(a) for a in numeros],
        ))

    descriptions = colonne(SERVICES_ASECNA, 1)
    services = colonne(SERVICES_ASECNA, 0)
    for service, description in SERVICES_ASECNA:
        questions.append(qcm(
            GENERALITES, 2,
            f"En quoi consiste {service} ?",
            f"À {description}", [f"À {autre}" for autre in descriptions],
        ))
        questions.append(qcm(
            GENERALITES, 3,
            f"Quel service de l'Agence a pour objet {de_(description)} ?",
            majuscule(service), [majuscule(s) for s in services],
        ))

    questions += [
        vrai_faux(GENERALITES, 1,
                  "L'ASECNA rend ses services au profit de plusieurs États, et "
                  "non d'un seul."),
        vrai_faux(GENERALITES, 2,
                  "La France est membre de l'ASECNA."),
        vrai_faux(GENERALITES, 2,
                  "L'ASECNA exploite des aéronefs de transport de passagers "
                  "pour le compte de ses États membres.", vrai=False),
        vrai_faux(GENERALITES, 3,
                  "Le siège de l'ASECNA a été transféré de Paris à Dakar."),
        vrai_faux(GENERALITES, 3,
                  "La FIR de Dakar se partage entre une partie terrestre et "
                  "une partie océanique."),
        vrai_faux(GENERALITES, 2,
                  "Les écoles de l'ASECNA ne forment que les agents de "
                  "l'Agence, à l'exclusion de tout élève extérieur.", vrai=False),
        vrai_faux(GENERALITES, 4,
                  "L'OACI est une institution spécialisée des Nations unies."),
    ]
    return questions


# =============================================================================
# 2. Les règles de gestion du suivi des agents
# =============================================================================

# (thème, ce que le règlement prévoit)
#
# Les numéros de règle — RG1, RG2… — sont des repères du dossier de
# conception. L'application ne les affiche nulle part : interroger un agent
# dessus ne mesurerait que sa mémoire d'une numérotation interne. Seule la
# substance de la règle est évaluée.
REGLES = [
    ("la durée de la période d'essai",
     "la période d'essai dure trois mois"),
    ("le renouvellement de la période d'essai",
     "la période d'essai n'est renouvelable qu'une seule fois"),
    ("le lancement de l'évaluation de fin d'essai",
     "l'évaluation de fin de période d'essai est lancée avant le terme de la période"),
    ("la composition de l'évaluation d'essai",
     "l'évaluation d'essai comporte trois parties : généralités, technique et unité"),
    ("le seuil de réussite du mentorat",
     "le mentorat est réussi à partir de 70 sur 100"),
    ("le nombre de mentorats par agent",
     "un agent n'a qu'un seul mentorat en cours"),
    ("l'effet d'une consignation postérieure au visa",
     "toute activité consignée après le visa relance la validation du carnet"),
    ("la difficulté et les versions des questions",
     "la difficulté d'une question va de 1 à 5, et une question déjà utilisée "
     "n'est pas modifiée sur place"),
    ("le cloisonnement des données",
     "un agent ne voit que ses propres données"),
    ("la communication de la note",
     "la note n'est communiquée à l'agent qu'après validation de la correction"),
    ("le téléchargement des documents",
     "seul un document validé peut être téléchargé"),
    ("le nombre de compositions par évaluation",
     "un agent ne compose une évaluation qu'une seule fois"),
    ("le nombre de mentorés par mentor",
     "un mentor ne suit qu'un seul mentoré à la fois"),
    ("la périodicité du maintien de qualification",
     "le maintien de qualification est dû tous les deux ans"),
    ("le mode de tirage des questions",
     "le tirage des questions se fait sans remise"),
    ("le cumul des rôles",
     "un agent peut cumuler plusieurs rôles"),
    ("le créneau d'accès à une évaluation",
     "une évaluation n'est accessible qu'entre son heure d'ouverture et son "
     "heure de fermeture"),
    ("la taille des fichiers déposés",
     "un fichier déposé ne dépasse pas 5 Mo"),
]


def _regles_de_gestion() -> list:
    questions = []
    enonces = colonne(REGLES, 1)
    for theme, enonce in REGLES:
        questions.append(qcm(
            GENERALITES, 3,
            f"Que prévoit le règlement de l'unité sur {theme} ?",
            majuscule(que(enonce)),
            [majuscule(que(autre)) for autre in enonces],
        ))
        questions.append(vrai_faux(
            GENERALITES, 2,
            f"Dans l'unité, {enonce}.",
        ))

    questions += [
        qcm(GENERALITES, 1, "Quelle est la durée réglementaire de la période d'essai ?",
            "Trois mois, renouvelable une seule fois",
            ["Six mois, non renouvelable",
             "Un an, renouvelable deux fois",
             "Deux mois, renouvelable sans limite"]),
        qcm(GENERALITES, 2, "À quelle fréquence le maintien de qualification est-il dû ?",
            "Tous les deux ans", ["Tous les ans", "Tous les cinq ans",
                                  "Une seule fois, à l'embauche"]),
        qcm(GENERALITES, 2, "À partir de quelle note un mentorat est-il réussi ?",
            "70 sur 100", ["50 sur 100", "60 sur 100", "80 sur 100"]),
        qcm(GENERALITES, 2, "Quelle est la taille maximale d'un fichier déposé dans l'application ?",
            "5 Mo", ["1 Mo", "10 Mo", "50 Mo"]),
        qcm(GENERALITES, 3, "Dans quelle plage la difficulté d'une question se situe-t-elle ?",
            "De 1 à 5", ["De 0 à 10", "De 1 à 3", "De 1 à 20"]),
        qcm(GENERALITES, 3, "Combien de parties une évaluation de fin de période d'essai comporte-t-elle ?",
            "Trois", ["Deux", "Quatre", "Cinq"]),
        qcm(GENERALITES, 2, "Quelles sont les trois parties d'une évaluation d'essai ?",
            "Généralités ASECNA, connaissances techniques et unité d'affectation",
            ["Théorie, pratique et entretien",
             "Écrit, oral et mise en situation",
             "Sécurité, qualité et environnement"]),
        qcm(GENERALITES, 4, "Que se passe-t-il si la banque ne contient pas assez de questions actives ?",
            "Le tirage est refusé : l'évaluation n'est pas engendrée avec moins de questions que demandé",
            ["Le tirage se fait avec remise, en répétant des questions",
             "L'évaluation est engendrée avec le nombre disponible",
             "Les questions désactivées sont réintégrées au tirage"]),
        qcm(GENERALITES, 3, "Que devient une question déjà utilisée que l'on modifie ?",
            "Une nouvelle version est créée, et l'ancienne sort de la banque active",
            ["Elle est modifiée sur place, ce qui change les copies déjà rendues",
             "Elle est supprimée avec les copies qui s'y rattachent",
             "Elle reste active dans ses deux versions"]),
        qcm(GENERALITES, 2, "Qui vise le carnet ARCEP d'un agent ?",
            "Le chef d'unité", ["L'instructeur", "Le mentor",
                                "Le représentant de l'ASECNA"]),
        qcm(GENERALITES, 3, "Quand un agent voit-il la note de sa copie ?",
            "Une fois la correction validée par l'évaluateur",
            ["Dès que la copie est soumise",
             "Dès que la correction provisoire est saisie",
             "À la fin de la période d'essai, quoi qu'il arrive"]),
        qcm(GENERALITES, 3, "Quel document un agent peut-il télécharger ?",
            "Un document validé, et lui seul",
            ["Tout document produit, quel que soit son statut",
             "Un document rejeté, pour le corriger",
             "Un document en attente, pour le relire"]),
        qcm(GENERALITES, 4, "Pourquoi une évaluation n'est-elle pas accessible en dehors de son créneau ?",
            "Parce que le règlement limite l'accès à l'intervalle entre l'ouverture et la fermeture",
            ["Parce que le serveur est arrêté hors des heures ouvrables",
             "Parce que l'évaluateur doit être connecté en même temps",
             "Parce que la banque de questions est vidée après usage"]),
        vrai_faux(GENERALITES, 2,
                  "Un agent peut composer deux fois la même évaluation s'il "
                  "n'est pas satisfait de sa note.", vrai=False),
        vrai_faux(GENERALITES, 2,
                  "Un même agent peut être à la fois agent et mentor."),
        vrai_faux(GENERALITES, 3,
                  "Un compte d'agent se supprime lorsqu'il quitte l'unité.",
                  vrai=False),
        vrai_faux(GENERALITES, 3,
                  "La désactivation d'un compte préserve l'historique de "
                  "l'agent."),
        vrai_faux(GENERALITES, 2,
                  "Toute connexion à l'application est journalisée."),
        vrai_faux(GENERALITES, 4,
                  "La date de fin de la période d'essai est saisie à la main "
                  "par le chef d'unité.", vrai=False),
        vrai_faux(GENERALITES, 3,
                  "Un rejet de document exige un motif."),
    ]
    return questions


# =============================================================================
# 3. Sécurité, qualité et conduite professionnelle
# =============================================================================

# (notion, définition)
CULTURE = [
    ("le système de gestion de la sécurité",
     "l'ensemble organisé des moyens par lesquels un organisme maîtrise ses risques"),
    ("la culture juste",
     "le principe selon lequel une erreur déclarée de bonne foi n'est pas sanctionnée"),
    ("le compte rendu d'événement",
     "le signalement d'un fait qui a affecté, ou aurait pu affecter, la sécurité"),
    ("l'analyse des risques",
     "l'examen méthodique de ce qui peut mal tourner, de sa probabilité et de sa gravité"),
    ("la traçabilité des interventions",
     "la possibilité de retrouver qui est intervenu, quand, et sur quoi"),
]


def _culture() -> list:
    questions = []
    definitions = colonne(CULTURE, 1)
    notions = colonne(CULTURE, 0)
    for notion, definition in CULTURE:
        questions.append(qcm(
            GENERALITES, 3,
            f"Que désigne {notion} ?",
            majuscule(definition), [majuscule(d) for d in definitions],
        ))
        questions.append(qcm(
            GENERALITES, 4,
            f"Comment nomme-t-on {definition} ?",
            majuscule(notion), [majuscule(n) for n in notions],
        ))

    questions += [
        vrai_faux(GENERALITES, 2,
                  "Signaler une erreur que l'on a commise soi-même fait partie "
                  "du travail."),
        vrai_faux(GENERALITES, 2,
                  "Un incident sans conséquence n'a pas à être signalé.",
                  vrai=False),
        qcm(GENERALITES, 3, "Pourquoi consigne-t-on les interventions dans un carnet ?",
            "Pour garder la trace de ce qui a été fait, par qui, et pouvoir en rendre compte",
            ["Pour calculer la prime de l'agent",
             "Pour satisfaire une obligation purement comptable",
             "Pour remplacer la maintenance préventive"]),
        qcm(GENERALITES, 2, "Que doit faire un agent qui ne sait pas effectuer une opération ?",
            "Demander à son encadrement plutôt que d'improviser",
            ["Essayer jusqu'à ce que cela fonctionne",
             "Reporter l'intervention sans en parler",
             "Confier l'opération à un collègue sans le prévenir"]),
    ]
    return questions


# =============================================================================
# 4. États membres, sigles du métier, et l'application elle-même
# =============================================================================

# Les États membres **confirmés par les documents publics consultés**. La
# liste complète en compte dix-sept, plus la France ; seuls ceux-ci sont
# utilisés pour des énoncés, afin de ne rien affirmer qui ne soit vérifié.
ETATS_MEMBRES_VERIFIES = [
    "le Bénin", "le Burkina Faso", "le Cameroun", "la République centrafricaine",
    "les Comores", "le Congo", "le Niger", "le Sénégal", "le Tchad", "le Togo",
    "la France",
]

# (sigle, signification)
SIGLES_AERONAUTIQUES = [
    ("ATS", "les services de la circulation aérienne"),
    ("ATC", "le contrôle de la circulation aérienne"),
    ("AIS", "le service d'information aéronautique"),
    ("SAR", "la recherche et le sauvetage"),
    ("FIR", "la région d'information de vol"),
    ("TMA", "la région de contrôle terminale"),
    ("CTR", "la zone de contrôle d'aérodrome"),
    ("TWR", "la tour de contrôle"),
    ("CNS", "les communications, la navigation et la surveillance"),
    ("ATM", "la gestion du trafic aérien"),
    ("MET", "l'assistance météorologique à la navigation aérienne"),
    ("UTC", "le temps universel coordonné"),
]

# (rôle, ce qu'il fait dans l'application)
ROLES = [
    ("l'agent", "suivre son parcours, composer ses évaluations et tenir son carnet"),
    ("le mentor", "accompagner un mentoré et l'évaluer au terme du mentorat"),
    ("l'instructeur", "déposer les supports de cours mis à disposition des agents"),
    ("l'évaluateur", "tenir la banque de questions, générer les évaluations et corriger les copies"),
    ("le chef d'unité", "ouvrir les périodes d'essai, affecter les mentors et viser les carnets"),
    ("le responsable", "valider les documents produits et suivre les échéances"),
    ("l'administrateur", "gérer les comptes, les rôles, les unités et le journal des connexions"),
]


def _etats_sigles_et_application() -> list:
    questions = []

    for etat in ETATS_MEMBRES_VERIFIES:
        questions.append(vrai_faux(
            GENERALITES, 2, f"{majuscule(etat)} est membre de l'ASECNA.",
        ))

    significations = colonne(SIGLES_AERONAUTIQUES, 1)
    sigles = colonne(SIGLES_AERONAUTIQUES, 0)
    for sigle, signification in SIGLES_AERONAUTIQUES:
        questions.append(qcm(
            GENERALITES, 3,
            f"Que désigne le sigle {sigle} ?",
            majuscule(signification), [majuscule(s) for s in significations],
        ))
        questions.append(qcm(
            GENERALITES, 4,
            f"Quel sigle désigne {signification} ?",
            sigle, sigles,
        ))

    activites = colonne(ROLES, 1)
    titres = colonne(ROLES, 0)
    for role, activite in ROLES:
        questions.append(qcm(
            GENERALITES, 2,
            f"Que fait {role} dans l'application ?",
            f"Il peut {activite}", [f"Il peut {autre}" for autre in activites],
        ))
        questions.append(qcm(
            GENERALITES, 3,
            f"Quel rôle permet {de_(activite)} ?",
            majuscule(role), [majuscule(t) for t in titres],
        ))

    questions += [
        qcm(GENERALITES, 2, "Combien de rôles l'application distingue-t-elle ?",
            "Sept", ["Trois", "Cinq", "Dix"]),
        vrai_faux(GENERALITES, 3,
                  "Un agent peut détenir plusieurs rôles à la fois."),
        vrai_faux(GENERALITES, 3,
                  "Le filtrage du menu suffit à protéger les écrans : le "
                  "serveur n'a pas à contrôler les droits.", vrai=False),
        qcm(GENERALITES, 3, "Pourquoi le contrôle d'accès est-il appliqué par le serveur ?",
            "Parce qu'un menu masqué côté navigateur n'empêche pas d'appeler l'interface directement",
            ["Parce que le navigateur est trop lent pour le faire",
             "Parce que le menu change selon la langue",
             "Parce que les rôles sont stockés sur le poste de l'agent"]),
    ]
    return questions


# =============================================================================
# 5. Le document administratif, et les métiers de la navigation aérienne
#
# Les pièces que l'unité produit — rapports, bordereau, carnet — suivent les
# usages de la rédaction administrative. Un agent qui les signe ou les
# transmet doit en connaître les parties.
# =============================================================================

# (partie du document, ce qu'elle porte)
PARTIES_DOCUMENT = [
    ("le timbre", "l'identité de l'organisme, du service et de l'unité, en haut à gauche"),
    ("la mention du lieu et de la date", "le lieu d'établissement et la date, en toutes lettres"),
    ("la référence", "le numéro sous lequel la pièce est enregistrée"),
    ("l'objet", "la raison d'être de la pièce, en une phrase"),
    ("la suscription", "le destinataire auquel la pièce est adressée"),
    ("le corps", "le fond de la pièce, tableaux et paragraphes"),
    ("le bloc de signature", "la qualité du signataire et l'espace où il signe"),
    ("les ampliations", "la liste de ceux qui en reçoivent copie"),
]

# (métier, ce qu'il fait)
METIERS = [
    ("le contrôleur de la circulation aérienne",
     "assurer l'écoulement sûr et ordonné du trafic depuis une position de travail"),
    ("le technicien CNS",
     "entretenir les moyens de communication, de radionavigation et de surveillance"),
    ("le technicien énergie et balisage",
     "garantir l'alimentation électrique des installations et le balisage lumineux"),
    ("le prévisionniste",
     "élaborer les prévisions remises aux équipages"),
    ("l'agent d'information aéronautique",
     "publier et tenir à jour les données nécessaires aux vols"),
    ("le pompier d'aérodrome",
     "assurer le sauvetage et la lutte contre l'incendie sur la plate-forme"),
    ("l'instructeur",
     "former les agents et entretenir leurs compétences"),
]


def _document_et_metiers() -> list:
    questions = []

    contenus = colonne(PARTIES_DOCUMENT, 1)
    parties = colonne(PARTIES_DOCUMENT, 0)
    for partie, contenu in PARTIES_DOCUMENT:
        questions.append(qcm(
            GENERALITES, 3,
            f"Que porte {partie} d'une pièce administrative ?",
            majuscule(contenu), [majuscule(c) for c in contenus],
        ))
        questions.append(qcm(
            GENERALITES, 4,
            f"Quelle partie d'une pièce administrative porte {contenu} ?",
            majuscule(partie), [majuscule(p) for p in parties],
        ))

    roles = colonne(METIERS, 1)
    metiers = colonne(METIERS, 0)
    for metier, role in METIERS:
        questions.append(qcm(
            GENERALITES, 2,
            f"En quoi consiste le métier {du(metier)} ?",
            majuscule(de_(role)), [majuscule(de_(autre)) for autre in roles],
        ))
        questions.append(qcm(
            GENERALITES, 3,
            f"Quel métier consiste à {role} ?",
            majuscule(metier), [majuscule(m) for m in metiers],
        ))

    questions += [
        qcm(GENERALITES, 2, "Sur quelle pièce porte-t-on une suscription ?",
            "Sur une pièce adressée à un destinataire, comme un bordereau d'envoi",
            ["Sur toute pièce, adressée ou non",
             "Sur les seuls rapports versés au dossier",
             "Sur les registres tenus au quotidien"]),
        qcm(GENERALITES, 3, "À quoi sert le numéro de référence d'une pièce ?",
            "À la retrouver au registre où elle a été enregistrée",
            ["À classer les pièces par ordre d'importance",
             "À indiquer le nombre de pages",
             "À désigner le service destinataire"]),
        vrai_faux(GENERALITES, 2,
                  "Une pièce administrative porte toujours la date et le lieu "
                  "où elle a été établie."),
        vrai_faux(GENERALITES, 3,
                  "Les ampliations désignent les pages supplémentaires d'un "
                  "document.", vrai=False),
        vrai_faux(GENERALITES, 2,
                  "Le bloc de signature annonce la qualité du signataire avant "
                  "son nom."),
        qcm(GENERALITES, 3, "Que signifie « pour attribution » dans la colonne d'observations d'un bordereau ?",
            "Que la pièce est transmise au destinataire pour qu'il la traite",
            ["Que la pièce est transmise à titre de simple information",
             "Que la pièce doit être retournée après lecture",
             "Que la pièce est confidentielle"]),
    ]
    return questions


# =============================================================================
# Assemblage
# =============================================================================

def construire() -> list:
    """La partie « généralités ASECNA » de la banque."""
    return (
        _institution()
        + _regles_de_gestion()
        + _culture()
        + _etats_sigles_et_application()
        + _document_et_metiers()
    )
