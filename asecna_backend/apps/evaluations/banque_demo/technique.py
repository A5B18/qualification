"""
Partie « Connaissances techniques » de la banque de démonstration (RG4).

Trois domaines, demandés pour l'unité QIP :

1. **l'informatique** — réseaux, systèmes, bases de données, sécurité, matériel ;
2. **les équipements informatiques de l'aviation** — messagerie aéronautique,
   systèmes de traitement, données météorologiques d'exploitation ;
3. **la maintenance des radios et des autres équipements** — radionavigation,
   mesures, antennes, énergie, méthode de maintenance.

Les faits sont ceux des normes et de l'usage courant du métier (bandes de
l'Annexe 10 de l'OACI, ports de l'IANA, couches du modèle OSI). Les **comptes
et les noms** du jeu de démonstration restent fictifs, mais les **connaissances
évaluées sont réelles** : une banque faite de questions inventées ne
démontrerait rien.
"""

from ._commun import au, colonne, de_, du, lorsque, majuscule, qcm, que, vrai_faux

TECHNIQUE = 'technique'


# =============================================================================
# 1. Radionavigation et radiocommunication
# =============================================================================

# (groupe nominal avec son article, bande de fréquence, rôle)
#
# L'article est porté par le référentiel : « le » convient au VOR mais pas à
# la VHF ni à l'ADS-B, et un moule ne peut pas le deviner.
RADIONAVIGATION = [
    ("le VOR", "108 – 117,975 MHz",
     "donner l'azimut magnétique de l'aéronef par rapport à la station"),
    ("le localizer d'ILS", "108,10 – 111,95 MHz",
     "guider l'aéronef dans l'axe de la piste"),
    ("le glide path d'ILS", "328,6 – 335,4 MHz",
     "guider l'aéronef sur le plan de descente"),
    ("le DME", "962 – 1213 MHz",
     "mesurer la distance oblique entre l'aéronef et la station"),
    ("le NDB", "190 – 1750 kHz",
     "fournir un relèvement au radiocompas (ADF)"),
    ("la radioborne (marker)", "75 MHz",
     "signaler le passage à la verticale d'un point de l'approche"),
    ("la VHF air-sol", "118 – 136,975 MHz",
     "assurer la phonie entre le contrôleur et le pilote"),
    ("la HF aéronautique", "2,8 – 22 MHz",
     "assurer la phonie à grande distance, hors de portée de la VHF"),
    ("le radar primaire (PSR)", "2,7 – 2,9 GHz (bande S)",
     "détecter un écho sans aucune coopération de l'aéronef"),
    ("le radar secondaire (SSR)", "1030 MHz à l'interrogation, 1090 MHz à la réponse",
     "interroger le transpondeur de l'aéronef et recevoir sa réponse"),
    ("le récepteur GPS (L1)", "1575,42 MHz",
     "déterminer la position à partir des satellites"),
    ("la balise de détresse (ELT)", "406 MHz",
     "émettre l'alerte de détresse vers le système Cospas-Sarsat"),
    ("le radioaltimètre", "4200 – 4400 MHz",
     "mesurer la hauteur de l'aéronef au-dessus du sol survolé"),
    ("l'ADS-B", "1090 MHz (squitter long)",
     "diffuser la position que l'aéronef a lui-même déterminée"),
    ("le MLS", "5031 – 5090,7 MHz",
     "assurer un guidage d'approche de précision par micro-ondes"),
]


def _radionavigation() -> list:
    questions = []
    bandes = colonne(RADIONAVIGATION, 1)
    roles = colonne(RADIONAVIGATION, 2)
    noms = colonne(RADIONAVIGATION, 0)

    for nom, bande, role in RADIONAVIGATION:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quelle bande de fréquence est attribuée {au(nom)} ?",
            bande, bandes,
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"À quoi sert {nom} ?",
            f"À {role}",
            [f"À {autre}" for autre in roles],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel équipement permet {de_(role)} ?",
            majuscule(nom), [majuscule(autre) for autre in noms],
        ))
    return questions


# (code, situation)
CODES_TRANSPONDEUR = [
    ("7500", "une capture illicite de l'aéronef"),
    ("7600", "une panne de radiocommunication"),
    ("7700", "une situation de détresse"),
]

# (mode, information rendue)
MODES_SSR = [
    ("mode A", "l'identité, sous la forme d'un code à quatre chiffres"),
    ("mode C", "l'altitude-pression de l'aéronef"),
    ("mode S", "l'adresse unique de l'aéronef et des données sélectives"),
]


def _transpondeur() -> list:
    questions = []
    codes = colonne(CODES_TRANSPONDEUR, 0)
    situations = colonne(CODES_TRANSPONDEUR, 1)
    for code, situation in CODES_TRANSPONDEUR:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Que signale un transpondeur affichant le code {code} ?",
            majuscule(situation), [majuscule(s) for s in situations], maximum=2,
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel code un équipage affiche-t-il pour signaler {situation} ?",
            code, codes, maximum=2,
        ))

    modes = colonne(MODES_SSR, 0)
    informations = colonne(MODES_SSR, 1)
    for mode, information in MODES_SSR:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Que rend le transpondeur interrogé en {mode} ?",
            majuscule(information), [majuscule(i) for i in informations], maximum=2,
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quel mode d'interrogation donne {information} ?",
            f"Le {mode}", [f"Le {autre}" for autre in modes], maximum=2,
        ))

    questions.append(vrai_faux(
        TECHNIQUE, 2,
        "Le radar primaire a besoin que l'aéronef embarque un transpondeur "
        "pour le détecter.", vrai=False,
    ))
    questions.append(vrai_faux(
        TECHNIQUE, 2,
        "Le radar secondaire fournit l'identification de l'aéronef, que le "
        "radar primaire ne donne pas.",
    ))
    questions.append(vrai_faux(
        TECHNIQUE, 3,
        "Un ILS comprend un localizer et un glide path.",
    ))
    questions.append(vrai_faux(
        TECHNIQUE, 4,
        "Le DME mesure la distance au sol, et non la distance oblique.",
        vrai=False,
    ))
    return questions


# =============================================================================
# 2. Réseaux informatiques
# =============================================================================

# (port, service)
PORTS = [
    (21, "FTP"), (22, "SSH"), (23, "Telnet"), (25, "SMTP"), (53, "DNS"),
    (67, "DHCP, côté serveur"), (80, "HTTP"), (110, "POP3"), (123, "NTP"),
    (143, "IMAP"), (161, "SNMP"), (389, "LDAP"), (443, "HTTPS"),
    (514, "syslog"), (636, "LDAPS"), (3306, "MySQL"), (3389, "RDP"),
    (5432, "PostgreSQL"),
]

# (numéro, nom, rôle)
COUCHES_OSI = [
    (1, "physique", "transmettre les bits sur le support"),
    (2, "liaison de données", "acheminer les trames entre deux machines du même réseau"),
    (3, "réseau", "router les paquets d'un réseau à l'autre"),
    (4, "transport", "assurer l'acheminement de bout en bout, avec TCP ou UDP"),
    (5, "session", "ouvrir, entretenir et fermer les sessions"),
    (6, "présentation", "mettre en forme, chiffrer et comprimer les données"),
    (7, "application", "offrir les services aux programmes de l'utilisateur"),
]

# (préfixe, nombre d'adresses d'hôte)
PREFIXES = [
    ("/24", "254"), ("/25", "126"), ("/26", "62"), ("/27", "30"),
    ("/28", "14"), ("/29", "6"), ("/30", "2"),
]


def _reseaux() -> list:
    questions = []

    services = colonne(PORTS, 1)
    numeros = [str(p) for p in colonne(PORTS, 0)]
    for port, service in PORTS:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel service écoute par défaut sur le port {port} ?",
            service, services,
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Sur quel port le service {service} écoute-t-il par défaut ?",
            str(port), numeros,
        ))

    noms_couches = [f"la couche {n} ({nom})" for n, nom, _r in COUCHES_OSI]
    roles_couches = colonne(COUCHES_OSI, 2)
    for numero, nom, role in COUCHES_OSI:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel est le rôle de la couche {numero} du modèle OSI ?",
            majuscule(role), [majuscule(r) for r in roles_couches],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quelle couche du modèle OSI a pour rôle {de_(role)} ?",
            f"La couche {numero} ({nom})",
            [majuscule(c) for c in noms_couches],
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel est le numéro de la couche « {nom} » du modèle OSI ?",
            str(numero), [str(n) for n, _nom, _r in COUCHES_OSI],
        ))

    hotes = colonne(PREFIXES, 1)
    prefixes = colonne(PREFIXES, 0)
    for prefixe, nombre in PREFIXES:
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Combien d'adresses d'hôte un réseau en {prefixe} offre-t-il ?",
            nombre, hotes,
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quel préfixe découpe un réseau en {nombre} adresses d'hôte ?",
            prefixe, prefixes,
        ))

    reseaux_prives = [
        ("10.0.0.0/8", "la plage privée de classe A"),
        ("172.16.0.0/12", "la plage privée de classe B"),
        ("192.168.0.0/16", "la plage privée de classe C"),
        ("127.0.0.0/8", "la boucle locale"),
        ("169.254.0.0/16", "l'adressage automatique, quand aucun serveur DHCP ne répond"),
    ]
    plages = colonne(reseaux_prives, 0)
    usages = colonne(reseaux_prives, 1)
    for plage, usage in reseaux_prives:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"À quoi correspond la plage {plage} ?",
            f"À {usage}", [f"À {autre}" for autre in usages],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quelle plage d'adresses correspond à {usage} ?",
            plage, plages,
        ))

    questions += [
        vrai_faux(TECHNIQUE, 2,
                  "TCP établit une connexion avant d'échanger les données, "
                  "contrairement à UDP."),
        vrai_faux(TECHNIQUE, 3,
                  "UDP garantit que les datagrammes arrivent dans l'ordre d'émission.",
                  vrai=False),
        vrai_faux(TECHNIQUE, 2,
                  "Une adresse MAC est codée sur six octets."),
        vrai_faux(TECHNIQUE, 3,
                  "Un commutateur travaille sur les adresses IP, un routeur sur "
                  "les adresses MAC.", vrai=False),
        vrai_faux(TECHNIQUE, 2,
                  "Un VLAN permet de séparer logiquement plusieurs réseaux sur "
                  "un même commutateur."),
        qcm(TECHNIQUE, 2, "Que fait un serveur DHCP ?",
            "Il attribue automatiquement une configuration IP aux machines du réseau",
            ["Il traduit les noms de domaine en adresses IP",
             "Il filtre les paquets entrants selon des règles",
             "Il synchronise l'horloge des machines du réseau"]),
        qcm(TECHNIQUE, 2, "Que fait un serveur DNS ?",
            "Il traduit les noms de domaine en adresses IP",
            ["Il attribue une configuration IP aux machines",
             "Il relaie les messages électroniques",
             "Il distribue l'heure de référence"]),
        qcm(TECHNIQUE, 3, "À quoi sert le protocole NTP ?",
            "À synchroniser l'horloge des équipements sur une référence commune",
            ["À transférer des fichiers entre deux machines",
             "À superviser l'état des équipements du réseau",
             "À chiffrer les échanges entre un client et un serveur"]),
        qcm(TECHNIQUE, 3, "À quoi sert le protocole SNMP ?",
            "À interroger et superviser l'état des équipements du réseau",
            ["À résoudre les noms de domaine",
             "À attribuer des adresses IP",
             "À ouvrir une session distante en ligne de commande"]),
        qcm(TECHNIQUE, 4, "Que mesure la latence d'une liaison ?",
            "Le délai de transmission d'un bout à l'autre",
            ["Le débit maximal supportable",
             "Le nombre de paquets perdus par seconde",
             "La variation du délai d'un paquet à l'autre"]),
        qcm(TECHNIQUE, 4, "Que mesure la gigue (jitter) d'une liaison ?",
            "La variation du délai d'un paquet à l'autre",
            ["Le délai moyen de transmission",
             "Le débit utile de la liaison",
             "Le taux d'erreur binaire"]),
        qcm(TECHNIQUE, 2, "Quel câble relie couramment deux équipements d'une baie informatique ?",
            "Un cordon de brassage à paires torsadées, muni de connecteurs RJ45",
            ["Un câble coaxial muni de connecteurs N",
             "Une fibre optique monomode soudée",
             "Un cordon secteur à trois conducteurs"]),
        qcm(TECHNIQUE, 3, "Quel est l'avantage de la fibre optique sur le cuivre ?",
            "Elle porte le signal plus loin et ne craint pas les perturbations électromagnétiques",
            ["Elle se répare plus facilement sur le terrain",
             "Elle alimente les équipements en même temps qu'elle transporte les données",
             "Elle coûte systématiquement moins cher à poser"]),
    ]
    return questions


# =============================================================================
# 3. Systèmes, exploitation et matériel
# =============================================================================

# (commande, effet)
COMMANDES = [
    ("ls", "lister le contenu d'un répertoire"),
    ("ps", "afficher les processus en cours"),
    ("top", "suivre en continu la charge et les processus"),
    ("df", "afficher l'espace libre des systèmes de fichiers"),
    ("du", "mesurer l'espace occupé par un répertoire"),
    ("grep", "filtrer les lignes qui contiennent un motif"),
    ("chmod", "modifier les droits d'un fichier"),
    ("chown", "changer le propriétaire d'un fichier"),
    ("systemctl", "démarrer, arrêter ou interroger un service"),
    ("journalctl", "consulter le journal du système"),
    ("ip", "afficher et configurer les interfaces réseau"),
    ("ss", "lister les sockets ouverts"),
    ("ping", "vérifier qu'une machine distante répond"),
    ("traceroute", "afficher les routeurs traversés jusqu'à une destination"),
    ("dig", "interroger le service de noms"),
    ("tar", "regrouper des fichiers dans une archive"),
    ("crontab", "programmer une tâche périodique"),
    ("scp", "copier un fichier d'une machine à l'autre, de façon chiffrée"),
    ("uptime", "indiquer depuis combien de temps la machine fonctionne"),
    ("free", "afficher l'occupation de la mémoire"),
]

# (niveau, description)
NIVEAUX_RAID = [
    ("RAID 0", "réparti sans redondance : aucune tolérance de panne"),
    ("RAID 1", "en miroir : la même donnée est écrite sur deux disques"),
    ("RAID 5", "réparti avec parité : la perte d'un disque est supportée"),
    ("RAID 6", "réparti à double parité : la perte de deux disques est supportée"),
    ("RAID 10", "en miroir puis réparti : rapidité et tolérance de panne"),
]

# (composant, fonction)
COMPOSANTS = [
    ("le processeur", "exécuter les instructions des programmes"),
    ("la mémoire vive", "conserver les données en cours de traitement, le temps que la machine fonctionne"),
    ("le disque SSD", "conserver les données de façon permanente, sans pièce mobile"),
    ("la carte mère", "relier entre eux tous les composants de la machine"),
    ("l'alimentation", "convertir le secteur en tensions continues utilisables"),
    ("la carte réseau", "raccorder la machine au réseau local"),
    ("le commutateur", "aiguiller les trames entre les machines d'un même réseau"),
    ("le routeur", "faire passer les paquets d'un réseau à un autre"),
    ("le pare-feu", "filtrer les flux selon des règles"),
    ("l'onduleur", "alimenter les équipements pendant une coupure du secteur"),
    ("le commutateur KVM", "piloter plusieurs serveurs depuis un seul écran et un seul clavier"),
    ("la baie de brassage", "regrouper et organiser les raccordements du réseau"),
]


def _systemes() -> list:
    questions = []

    effets = colonne(COMMANDES, 1)
    noms = colonne(COMMANDES, 0)
    for commande, effet in COMMANDES:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Que fait la commande « {commande} » sous Linux ?",
            f"Elle permet {de_(effet)}",
            [f"Elle permet {de_(autre)}" for autre in effets],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quelle commande Linux permet {de_(effet)} ?",
            commande, noms,
        ))

    descriptions = colonne(NIVEAUX_RAID, 1)
    niveaux = colonne(NIVEAUX_RAID, 0)
    for niveau, description in NIVEAUX_RAID:
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Comment un volume en {niveau} est-il organisé ?",
            majuscule(description), [majuscule(d) for d in descriptions],
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quel niveau de RAID est {description} ?",
            niveau, niveaux,
        ))

    fonctions = colonne(COMPOSANTS, 1)
    materiels = colonne(COMPOSANTS, 0)
    for composant, fonction in COMPOSANTS:
        questions.append(qcm(
            TECHNIQUE, 1,
            f"Quelle est la fonction {du(composant)} ?",
            majuscule(fonction), [majuscule(f) for f in fonctions],
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel élément sert à {fonction} ?",
            majuscule(composant), [majuscule(m) for m in materiels],
        ))

    sauvegardes = [
        ("la sauvegarde complète", "copier la totalité des données à chaque passage"),
        ("la sauvegarde incrémentale", "ne copier que ce qui a changé depuis la sauvegarde précédente, quelle qu'elle soit"),
        ("la sauvegarde différentielle", "ne copier que ce qui a changé depuis la dernière sauvegarde complète"),
    ]
    principes = colonne(sauvegardes, 1)
    types = colonne(sauvegardes, 0)
    for type_sauvegarde, principe in sauvegardes:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"En quoi consiste {type_sauvegarde} ?",
            f"À {principe}", [f"À {autre}" for autre in principes], maximum=2,
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quelle sauvegarde consiste à {principe} ?",
            majuscule(type_sauvegarde), [majuscule(t) for t in types], maximum=2,
        ))

    questions += [
        qcm(TECHNIQUE, 3, "Que recommande la règle de sauvegarde dite « 3-2-1 » ?",
            "Trois copies des données, sur deux supports différents, dont une hors du site",
            ["Trois sauvegardes par jour, deux par semaine, une par mois",
             "Trois serveurs, deux baies de disques, un onduleur",
             "Trois niveaux de RAID, deux disques de secours, une restauration par an"]),
        vrai_faux(TECHNIQUE, 2,
                  "Une sauvegarde dont la restauration n'a jamais été essayée "
                  "ne garantit rien."),
        vrai_faux(TECHNIQUE, 3,
                  "Un RAID dispense de sauvegarder : il protège aussi contre "
                  "l'effacement accidentel d'un fichier.", vrai=False),
        qcm(TECHNIQUE, 2, "À quoi sert la virtualisation d'un serveur ?",
            "À faire tourner plusieurs machines virtuelles sur un même matériel",
            ["À accélérer le processeur au-delà de sa fréquence nominale",
             "À remplacer la sauvegarde des données",
             "À supprimer le besoin de système d'exploitation"]),
        qcm(TECHNIQUE, 4, "Qu'est-ce qu'un système d'exploitation ?",
            "Le logiciel qui gère le matériel et fait tourner les programmes de l'utilisateur",
            ["Un programme de traitement de texte",
             "Le micrologiciel gravé dans la carte réseau",
             "L'ensemble des fichiers de l'utilisateur"]),
        qcm(TECHNIQUE, 3, "Que contient le BIOS, ou l'UEFI, d'une machine ?",
            "Le micrologiciel qui initialise le matériel avant de démarrer le système",
            ["Les fichiers personnels de l'utilisateur",
             "La table de routage du réseau local",
             "Le journal des connexions de la machine"]),
    ]
    return questions


# =============================================================================
# 4. Bases de données
# =============================================================================

# (instruction, effet)
SQL = [
    ("SELECT", "lire des lignes dans une ou plusieurs tables"),
    ("INSERT", "ajouter une ligne à une table"),
    ("UPDATE", "modifier des lignes existantes"),
    ("DELETE", "supprimer des lignes"),
    ("CREATE TABLE", "créer une table"),
    ("ALTER TABLE", "modifier la structure d'une table existante"),
    ("JOIN", "rapprocher deux tables sur une colonne commune"),
    ("GROUP BY", "regrouper les lignes pour un calcul d'agrégat"),
    ("ORDER BY", "trier le résultat"),
    ("COMMIT", "valider définitivement une transaction"),
    ("ROLLBACK", "annuler une transaction en cours"),
    ("CREATE INDEX", "accélérer la recherche sur une colonne"),
]

# (lettre, propriété, définition)
# (propriété, forme avec article, définition)
ACID = [
    ("atomicité", "l'atomicité", "une transaction s'applique en entier, ou pas du tout"),
    ("cohérence", "la cohérence", "la base passe d'un état valide à un autre état valide"),
    ("isolation", "l'isolation", "deux transactions simultanées ne se perturbent pas"),
    ("durabilité", "la durabilité", "une transaction validée survit à une panne"),
]


def _bases_de_donnees() -> list:
    questions = []
    effets = colonne(SQL, 1)
    instructions = colonne(SQL, 0)
    for instruction, effet in SQL:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Que permet l'instruction SQL « {instruction} » ?",
            f"De {effet}", [f"De {autre}" for autre in effets],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quelle instruction SQL permet {de_(effet)} ?",
            instruction, instructions,
        ))

    definitions = colonne(ACID, 2)
    articles = colonne(ACID, 1)
    for propriete, article, definition in ACID:
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Que garantit la propriété {de_(propriete)} d'une transaction ?",
            majuscule(definition), [majuscule(d) for d in definitions], maximum=3,
        ))
        questions.append(qcm(
            TECHNIQUE, 5,
            f"Quelle propriété ACID garantit {que(definition)} ?",
            majuscule(article), [majuscule(autre) for autre in articles], maximum=3,
        ))

    questions += [
        qcm(TECHNIQUE, 2, "À quoi sert une clé primaire ?",
            "À identifier chaque ligne d'une table de façon unique",
            ["À relier une table à une autre",
             "À trier automatiquement les lignes",
             "À chiffrer le contenu d'une colonne"]),
        qcm(TECHNIQUE, 3, "À quoi sert une clé étrangère ?",
            "À référencer la clé primaire d'une autre table, et à garantir que la référence existe",
            ["À identifier chaque ligne de façon unique",
             "À accélérer les recherches sur une colonne",
             "À interdire les valeurs nulles dans une colonne"]),
        vrai_faux(TECHNIQUE, 3,
                  "Un index accélère la lecture, mais ralentit l'écriture."),
        vrai_faux(TECHNIQUE, 2,
                  "Une sauvegarde de base de données se fait en copiant les "
                  "fichiers pendant que le serveur écrit dedans.", vrai=False),
        qcm(TECHNIQUE, 4, "Qu'est-ce qu'une injection SQL ?",
            "Une attaque qui glisse du code SQL dans une saisie mal contrôlée",
            ["Une méthode d'insertion massive de lignes",
             "Une optimisation du moteur de requêtes",
             "Un format d'export des données"]),
        qcm(TECHNIQUE, 3, "Que fait une transaction annulée par ROLLBACK ?",
            "Elle laisse la base exactement dans l'état où elle était avant",
            ["Elle applique la moitié des modifications",
             "Elle supprime la table concernée",
             "Elle verrouille la base jusqu'au redémarrage"]),
    ]
    return questions


# =============================================================================
# 5. Sécurité des systèmes d'information
# =============================================================================

# (critère, définition)
# (forme avec article, nom nu, définition)
CRITERES = [
    ("la confidentialité", "confidentialité",
     "seules les personnes autorisées accèdent à l'information"),
    ("l'intégrité", "intégrité",
     "l'information n'est pas modifiée à l'insu de son propriétaire"),
    ("la disponibilité", "disponibilité",
     "l'information est accessible quand on en a besoin"),
    ("la traçabilité", "traçabilité",
     "toute action est enregistrée et rattachable à son auteur"),
]

# (menace, description)
MENACES = [
    ("l'hameçonnage", "un message imite un correspondant de confiance pour soutirer des identifiants"),
    ("le rançongiciel", "un programme chiffre les fichiers et réclame une rançon"),
    ("le déni de service", "un équipement est saturé de requêtes jusqu'à ne plus répondre"),
    ("l'ingénierie sociale", "l'attaquant manipule une personne plutôt qu'une machine"),
    ("l'élévation de privilèges", "un compte ordinaire obtient des droits d'administration"),
]


def _securite() -> list:
    questions = []
    definitions = colonne(CRITERES, 2)
    criteres = colonne(CRITERES, 0)
    for critere, nom, definition in CRITERES:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Que recouvre le critère de sécurité « {nom} » ?",
            f"Le fait que {definition}",
            [f"Le fait que {autre}" for autre in definitions], maximum=3,
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel critère de sécurité est atteint lorsque {definition} ?",
            majuscule(critere), [majuscule(c) for c in criteres], maximum=3,
        ))

    descriptions = colonne(MENACES, 1)
    menaces = colonne(MENACES, 0)
    for menace, description in MENACES:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"En quoi consiste {menace} ?",
            f"Un cas où {description}",
            [f"Un cas où {autre}" for autre in descriptions],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Comment nomme-t-on l'attaque où {description} ?",
            majuscule(menace), [majuscule(m) for m in menaces],
        ))

    questions += [
        qcm(TECHNIQUE, 2, "Quelle différence y a-t-il entre authentification et autorisation ?",
            "L'authentification établit qui vous êtes, l'autorisation ce que vous avez le droit de faire",
            ["L'authentification porte sur les machines, l'autorisation sur les personnes",
             "Les deux mots désignent la même opération",
             "L'authentification vient après l'autorisation"]),
        qcm(TECHNIQUE, 3, "Qu'apporte l'authentification à deux facteurs ?",
            "Elle exige deux preuves de nature différente, ce qu'on sait et ce qu'on possède",
            ["Elle impose deux mots de passe différents",
             "Elle double la durée de la session",
             "Elle chiffre deux fois le mot de passe"]),
        qcm(TECHNIQUE, 4, "Qu'est-ce qu'un chiffrement symétrique ?",
            "Un chiffrement où la même clé sert à chiffrer et à déchiffrer",
            ["Un chiffrement où la clé publique chiffre et la clé privée déchiffre",
             "Un calcul d'empreinte qui ne se renverse pas",
             "Un encodage qui ne protège pas le contenu"]),
        qcm(TECHNIQUE, 4, "Qu'est-ce qu'un chiffrement asymétrique ?",
            "Un chiffrement où la clé publique chiffre et où seule la clé privée déchiffre",
            ["Un chiffrement où la même clé sert dans les deux sens",
             "Une compression réversible des données",
             "Un calcul d'empreinte à sens unique"]),
        qcm(TECHNIQUE, 4, "À quoi sert une fonction de hachage ?",
            "À calculer une empreinte qui ne permet pas de retrouver la donnée d'origine",
            ["À chiffrer un message avec une clé partagée",
             "À comprimer un fichier sans perte",
             "À signer un document avec la clé publique du destinataire"]),
        qcm(TECHNIQUE, 3, "Que garantit un certificat électronique valide sur un site en HTTPS ?",
            "Que le site est bien celui qu'il prétend être, et que l'échange est chiffré",
            ["Que le contenu du site a été vérifié par un tiers",
             "Que le site ne conserve aucune donnée personnelle",
             "Que le site est hébergé sur le réseau local"]),
        vrai_faux(TECHNIQUE, 1,
                  "Un mot de passe peut être partagé entre deux agents du même "
                  "service, à condition qu'ils travaillent ensemble.", vrai=False),
        vrai_faux(TECHNIQUE, 2,
                  "Les correctifs de sécurité doivent être appliqués même sur "
                  "un équipement qui n'est pas relié à Internet."),
        vrai_faux(TECHNIQUE, 2,
                  "Un pare-feu dispense d'un antivirus sur les postes.", vrai=False),
        qcm(TECHNIQUE, 3, "Que fait un réseau privé virtuel (VPN) ?",
            "Il transporte le trafic dans un tunnel chiffré, par-dessus un réseau non sûr",
            ["Il accélère la liaison en comprimant les données",
             "Il remplace l'adresse MAC des équipements",
             "Il supprime le besoin de mot de passe"]),
        qcm(TECHNIQUE, 4, "Pourquoi un compte d'administration ne sert-il pas au travail quotidien ?",
            "Parce qu'une erreur ou un programme malveillant y disposerait de tous les droits",
            ["Parce qu'il est plus lent à ouvrir",
             "Parce qu'il expire au bout d'une journée",
             "Parce qu'il n'autorise pas la messagerie"]),
    ]
    return questions


# =============================================================================
# 6. Équipements informatiques de l'aviation
# =============================================================================

# (sigle, définition)
SYSTEMES_AERO = [
    ("le RSFTA (AFTN)", "le réseau du service fixe aéronautique, qui achemine les messages d'exploitation"),
    ("l'AMHS", "la messagerie aéronautique normalisée appelée à remplacer le RSFTA"),
    ("l'AIS", "le service d'information aéronautique, qui publie l'AIP et les NOTAM"),
    ("l'AIP", "la publication d'information aéronautique d'un État"),
    ("le NOTAM", "l'avis diffusé aux navigants sur un changement temporaire"),
    ("le METAR", "le message d'observation météorologique régulière d'un aérodrome"),
    ("le SPECI", "le message d'observation spéciale, émis hors des échéances régulières"),
    ("le TAF", "la prévision météorologique d'aérodrome"),
    ("le SIGMET", "le message qui signale un phénomène météorologique dangereux en route"),
    ("l'OPMET", "l'ensemble des données météorologiques d'exploitation échangées entre centres"),
    ("le FDPS", "le système de traitement des plans de vol"),
    ("le RDPS", "le système de traitement des données radar"),
    ("la CWP", "la position de travail du contrôleur"),
    ("la station VSAT", "la station terrienne de petite ouverture qui porte la liaison satellite"),
    ("l'enregistreur réglementaire", "l'équipement qui conserve les communications sol-bord à fin d'enquête"),
]


def _aviation_informatique() -> list:
    questions = []
    definitions = colonne(SYSTEMES_AERO, 1)
    sigles = colonne(SYSTEMES_AERO, 0)
    for sigle, definition in SYSTEMES_AERO:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Qu'est-ce que {sigle} ?",
            majuscule(definition), [majuscule(d) for d in definitions],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Comment appelle-t-on {definition} ?",
            majuscule(sigle), [majuscule(s) for s in sigles],
        ))

    questions += [
        vrai_faux(TECHNIQUE, 2,
                  "Un message RSFTA porte un en-tête qui désigne les "
                  "destinataires par des indicateurs d'emplacement."),
        vrai_faux(TECHNIQUE, 3,
                  "L'AMHS et le RSFTA ne peuvent en aucun cas coexister sur un "
                  "même réseau.", vrai=False),
        vrai_faux(TECHNIQUE, 2,
                  "Un NOTAM a une date de fin de validité."),
        vrai_faux(TECHNIQUE, 3,
                  "Un METAR est une prévision, un TAF une observation.", vrai=False),
        qcm(TECHNIQUE, 2, "Pourquoi les serveurs d'un centre de contrôle sont-ils doublés ?",
            "Pour que la panne d'un serveur n'interrompe pas le service rendu aux aéronefs",
            ["Pour doubler la vitesse de traitement",
             "Pour satisfaire une règle comptable",
             "Pour permettre de travailler à deux sur la même machine"]),
        qcm(TECHNIQUE, 3, "Pourquoi l'heure des systèmes aéronautiques est-elle synchronisée ?",
            "Parce que les messages et les enregistrements doivent être horodatés de façon cohérente entre centres",
            ["Parce que les disques durs s'usent moins",
             "Parce que les licences logicielles l'exigent",
             "Parce que le réseau est plus rapide à l'heure juste"]),
        qcm(TECHNIQUE, 4, "Sur quelle référence horaire les messages aéronautiques sont-ils datés ?",
            "Sur le temps universel coordonné (UTC)",
            ["Sur l'heure légale de l'État survolé",
             "Sur l'heure locale du centre émetteur",
             "Sur l'heure du premier aérodrome de départ"]),
        qcm(TECHNIQUE, 3, "Quel est l'intérêt d'une liaison satellite VSAT pour un centre isolé ?",
            "Elle raccorde le centre au réseau sans dépendre d'une infrastructure terrestre",
            ["Elle supprime la latence de transmission",
             "Elle fonctionne sans alimentation électrique",
             "Elle remplace le radar secondaire"]),
        qcm(TECHNIQUE, 4, "Que fait un système de traitement des plans de vol ?",
            "Il reçoit, contrôle et distribue les plans de vol aux organismes concernés",
            ["Il calcule la trajectoire optimale à la place du pilote",
             "Il enregistre les communications radio",
             "Il pilote les feux de balisage de la piste"]),
    ]
    return questions


# =============================================================================
# 7. Mesures, antennes et maintenance
# =============================================================================

# (outil, usage)
OUTILS = [
    ("un analyseur de spectre", "observer la répartition d'un signal en fréquence"),
    ("un wattmètre", "mesurer la puissance délivrée par un émetteur"),
    ("un réflectomètre", "localiser un défaut le long d'un câble"),
    ("un oscilloscope", "observer un signal en fonction du temps"),
    ("un multimètre", "mesurer une tension, un courant ou une résistance"),
    ("un générateur de signal", "injecter un signal d'essai calibré dans une chaîne"),
    ("un mégohmmètre", "contrôler l'isolement d'un circuit"),
    ("une pince ampèremétrique", "mesurer un courant sans ouvrir le circuit"),
    ("un telluromètre", "mesurer la résistance d'une prise de terre"),
    ("un analyseur de réseau", "mesurer l'adaptation et le rapport d'ondes stationnaires d'une antenne"),
]

# (terme, définition)
MAINTENANCE = [
    ("la maintenance préventive", "intervenir avant la panne, selon un échéancier"),
    ("la maintenance corrective", "intervenir après la panne, pour remettre en service"),
    ("la maintenance conditionnelle", "intervenir à partir de l'état réel mesuré de l'équipement"),
    ("le MTBF", "le temps moyen de bon fonctionnement entre deux pannes"),
    ("le MTTR", "le temps moyen de remise en service après une panne"),
    ("la disponibilité", "la part du temps pendant laquelle l'équipement est apte au service"),
]


def _mesures_et_maintenance() -> list:
    questions = []

    usages = colonne(OUTILS, 1)
    instruments = colonne(OUTILS, 0)
    for outil, usage in OUTILS:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"À quoi sert {outil} ?",
            f"À {usage}", [f"À {autre}" for autre in usages],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel instrument permet {de_(usage)} ?",
            majuscule(outil), [majuscule(i) for i in instruments],
        ))

    definitions = colonne(MAINTENANCE, 1)
    termes = colonne(MAINTENANCE, 0)
    for terme, definition in MAINTENANCE:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Que désigne {terme} ?",
            f"Le fait d'{definition}" if definition.startswith('intervenir')
            else majuscule(definition),
            [(f"Le fait d'{autre}" if autre.startswith('intervenir') else majuscule(autre))
             for autre in definitions],
        ))
        if not definition.startswith('intervenir'):
            questions.append(qcm(
                TECHNIQUE, 4,
                f"Comment nomme-t-on {definition} ?",
                majuscule(terme), [majuscule(t) for t in termes],
            ))
        else:
            questions.append(qcm(
                TECHNIQUE, 4,
                f"Quelle maintenance consiste à {definition} ?",
                majuscule(terme), [majuscule(t) for t in termes],
            ))

    questions += [
        qcm(TECHNIQUE, 3, "Que vaut un gain de 3 dB en puissance ?",
            "Un doublement de la puissance", ["Une puissance multipliée par trois",
                                              "Une puissance multipliée par dix",
                                              "Une puissance inchangée"]),
        qcm(TECHNIQUE, 3, "Que vaut un gain de 10 dB en puissance ?",
            "Une puissance multipliée par dix", ["Un doublement de la puissance",
                                                 "Une puissance multipliée par cent",
                                                 "Une puissance divisée par deux"]),
        qcm(TECHNIQUE, 4, "Que vaut une atténuation de 3 dB ?",
            "La puissance est divisée par deux", ["La puissance est divisée par trois",
                                                  "La puissance est divisée par dix",
                                                  "La puissance est doublée"]),
        qcm(TECHNIQUE, 4, "Que mesure le rapport d'ondes stationnaires (ROS) d'une antenne ?",
            "L'adaptation entre la ligne et l'antenne : plus il est proche de 1, moins il y a de puissance réfléchie",
            ["La puissance totale rayonnée",
             "La directivité du diagramme de rayonnement",
             "La hauteur du pylône porteur"]),
        qcm(TECHNIQUE, 5, "Quelle valeur de ROS traduit une antenne parfaitement adaptée ?",
            "1", ["0", "3", "10"]),
        vrai_faux(TECHNIQUE, 3,
                  "Un ROS élevé renvoie de la puissance vers l'émetteur et peut "
                  "l'endommager."),
        qcm(TECHNIQUE, 3, "Qu'exprime le gain d'une antenne en dBi ?",
            "Sa capacité à concentrer le rayonnement dans une direction, comparée à une antenne isotrope",
            ["La puissance maximale qu'elle supporte",
             "Sa hauteur au-dessus du sol",
             "La largeur de la bande qu'elle couvre"]),
        qcm(TECHNIQUE, 2, "Quel câble raccorde couramment un émetteur à son antenne ?",
            "Un câble coaxial", ["Une paire torsadée non blindée",
                                 "Une fibre optique multimode",
                                 "Un cordon secteur"]),
        qcm(TECHNIQUE, 4, "Pourquoi un câble coaxial trop long dégrade-t-il la liaison ?",
            "Parce qu'il atténue le signal, d'autant plus que la fréquence est élevée",
            ["Parce qu'il modifie la fréquence d'émission",
             "Parce qu'il inverse la polarisation",
             "Parce qu'il augmente la puissance réfléchie à coup sûr"]),
        vrai_faux(TECHNIQUE, 2,
                  "Une antenne et son câble doivent être contrôlés après un "
                  "orage, même si l'équipement semble fonctionner."),
        qcm(TECHNIQUE, 2, "Pourquoi relie-t-on les équipements à la terre ?",
            "Pour écouler les courants de défaut et protéger les personnes et le matériel",
            ["Pour augmenter la puissance d'émission",
             "Pour réduire la consommation électrique",
             "Pour améliorer la portée des antennes"]),
        qcm(TECHNIQUE, 3, "À quoi sert un parafoudre sur une ligne d'antenne ?",
            "À dériver vers la terre les surtensions dues à la foudre, avant qu'elles n'atteignent l'équipement",
            ["À filtrer les fréquences parasites",
             "À amplifier le signal reçu",
             "À mesurer le courant de ligne"]),
        qcm(TECHNIQUE, 2, "Que fait un onduleur lors d'une coupure du secteur ?",
            "Il alimente les équipements sur batterie, sans interruption",
            ["Il coupe proprement les équipements",
             "Il démarre le groupe électrogène",
             "Il bascule le réseau sur une autre ligne téléphonique"]),
        qcm(TECHNIQUE, 3, "Pourquoi un groupe électrogène complète-t-il l'onduleur ?",
            "Parce que l'onduleur ne tient que le temps d'une batterie, là où le groupe tient une coupure longue",
            ["Parce que l'onduleur ne protège pas contre les surtensions",
             "Parce que le groupe est plus silencieux",
             "Parce que l'onduleur ne fonctionne qu'en courant continu"]),
        qcm(TECHNIQUE, 4, "Qu'est-ce que la consignation d'un équipement ?",
            "La mise hors tension vérifiée et signalée, avant toute intervention",
            ["L'enregistrement de l'intervention dans le carnet",
             "Le remplacement préventif d'une pièce d'usure",
             "Le transfert de l'équipement vers un autre site"]),
        vrai_faux(TECHNIQUE, 2,
                  "Une intervention sur un équipement sous tension se fait sans "
                  "habilitation particulière.", vrai=False),
        vrai_faux(TECHNIQUE, 1,
                  "Toute intervention de maintenance est consignée, avec sa date "
                  "et sa durée."),
        qcm(TECHNIQUE, 3, "Quel est le premier geste avant une bascule sur l'alimentation de secours ?",
            "Vérifier le groupe électrogène avant de basculer",
            ["Couper les départs puis relancer au hasard",
             "Basculer l'onduleur sans consignation",
             "Attendre le retour du réseau sans intervenir"]),
        qcm(TECHNIQUE, 2, "Que consigne-t-on après une intervention sur l'alimentation ?",
            "La consignation dans le carnet, avec l'heure et le contrôle des départs",
            ["Rien, l'intervention est tracée automatiquement",
             "Seulement la durée de la coupure",
             "Seulement le nom de l'intervenant"]),
    ]
    return questions


# =============================================================================
# 8. Électricité, électronique et instruments
#
# L'unité QIP suit des agents qui interviennent sur des équipements au sol :
# les bases de l'électricité et des composants font donc partie du socle
# technique attendu, au même titre que l'informatique.
# =============================================================================

# (grandeur, unité, symbole)
GRANDEURS = [
    ("la tension", "le volt", "V"),
    ("l'intensité du courant", "l'ampère", "A"),
    ("la résistance", "l'ohm", "Ω"),
    ("la puissance", "le watt", "W"),
    ("la fréquence", "le hertz", "Hz"),
    ("la capacité", "le farad", "F"),
    ("l'inductance", "le henry", "H"),
    ("l'énergie", "le joule", "J"),
    ("la charge électrique", "le coulomb", "C"),
]

# (composant, fonction)
COMPOSANTS_ELECTRONIQUES = [
    ("la résistance", "limiter le courant dans un circuit"),
    ("le condensateur", "emmagasiner une charge et filtrer les variations de tension"),
    ("la diode", "ne laisser passer le courant que dans un seul sens"),
    ("la diode électroluminescente", "émettre de la lumière lorsqu'elle est traversée par un courant"),
    ("le transistor", "commuter ou amplifier un signal"),
    ("le transformateur", "modifier le niveau d'une tension alternative"),
    ("le fusible", "ouvrir le circuit au-delà d'un courant donné"),
    ("le relais", "commander un circuit de puissance au moyen d'un signal de faible énergie"),
    ("le régulateur de tension", "maintenir une tension de sortie constante malgré les variations d'entrée"),
    ("le quartz", "fixer une fréquence de référence stable"),
]

# (sigle, principe)
MODULATIONS = [
    ("la modulation d'amplitude (AM)", "l'amplitude de la porteuse varie avec le signal"),
    ("la modulation de fréquence (FM)", "la fréquence de la porteuse varie avec le signal"),
    ("la modulation de phase (PM)", "la phase de la porteuse varie avec le signal"),
    ("la modulation par sauts de phase (PSK)", "l'information est portée par des changements de phase"),
    ("la modulation d'amplitude en quadrature (QAM)", "l'information est portée à la fois par l'amplitude et par la phase"),
]


def _electricite() -> list:
    questions = []

    unites = colonne(GRANDEURS, 1)
    symboles = colonne(GRANDEURS, 2)
    grandeurs = colonne(GRANDEURS, 0)
    for grandeur, unite_mesure, symbole in GRANDEURS:
        questions.append(qcm(
            TECHNIQUE, 1,
            f"Quelle unité mesure {grandeur} ?",
            majuscule(unite_mesure), [majuscule(autre) for autre in unites],
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Que mesure-t-on avec l'unité dont le symbole est « {symbole} » ?",
            majuscule(grandeur), [majuscule(g) for g in grandeurs],
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel est le symbole de l'unité qui mesure {grandeur} ?",
            symbole, symboles,
        ))

    fonctions = colonne(COMPOSANTS_ELECTRONIQUES, 1)
    composants = colonne(COMPOSANTS_ELECTRONIQUES, 0)
    for composant, fonction in COMPOSANTS_ELECTRONIQUES:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel est le rôle d'un composant comme {composant} ?",
            majuscule(de_(fonction)),
            [majuscule(de_(autre)) for autre in fonctions],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel composant sert à {fonction} ?",
            majuscule(composant), [majuscule(c) for c in composants],
        ))

    principes = colonne(MODULATIONS, 1)
    sigles = colonne(MODULATIONS, 0)
    for modulation, principe in MODULATIONS:
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Sur quel principe repose {modulation} ?",
            f"Sur le fait que {principe}",
            [f"Sur le fait que {autre}" for autre in principes],
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quelle modulation repose sur le fait que {principe} ?",
            majuscule(modulation), [majuscule(s) for s in sigles],
        ))

    questions += [
        qcm(TECHNIQUE, 2, "Qu'exprime la loi d'Ohm ?",
            "Que la tension est égale au produit de la résistance par l'intensité",
            ["Que la puissance est égale au carré de la tension",
             "Que l'intensité est égale au produit de la tension par la résistance",
             "Que la résistance est égale au produit de la tension par l'intensité"]),
        qcm(TECHNIQUE, 3, "Comment calcule-t-on la puissance d'un circuit en courant continu ?",
            "En multipliant la tension par l'intensité",
            ["En divisant la tension par l'intensité",
             "En additionnant la tension et l'intensité",
             "En multipliant la résistance par la fréquence"]),
        qcm(TECHNIQUE, 3, "Que devient l'intensité si la résistance double, à tension constante ?",
            "Elle est divisée par deux", ["Elle double",
                                          "Elle reste la même",
                                          "Elle est multipliée par quatre"]),
        qcm(TECHNIQUE, 2, "Quelle est la fréquence du réseau électrique en Afrique de l'Ouest ?",
            "50 Hz", ["60 Hz", "100 Hz", "400 Hz"]),
        vrai_faux(TECHNIQUE, 2,
                  "Un fusible protège le circuit, et non l'appareil qui y est "
                  "raccordé en priorité."),
        vrai_faux(TECHNIQUE, 3,
                  "La phonie VHF aéronautique utilise la modulation "
                  "d'amplitude."),
        vrai_faux(TECHNIQUE, 2,
                  "Un condensateur peut rester chargé après la mise hors "
                  "tension d'un équipement."),
        vrai_faux(TECHNIQUE, 1,
                  "Il est permis d'intervenir dans un coffret électrique sans "
                  "équipement de protection, si l'intervention est brève.",
                  vrai=False),
    ]
    return questions


# =============================================================================
# 9. Numération et codes du métier informatique
# =============================================================================

# (code, signification)
CODES_HTTP = [
    ("200", "la requête a abouti"),
    ("201", "la ressource a été créée"),
    ("204", "la requête a abouti, sans contenu à renvoyer"),
    ("301", "la ressource a été déplacée définitivement"),
    ("304", "la ressource n'a pas changé depuis la dernière demande"),
    ("400", "la requête est mal formée"),
    ("401", "le client n'est pas authentifié"),
    ("403", "le client est authentifié mais n'a pas le droit"),
    ("404", "la ressource demandée n'existe pas"),
    ("405", "la méthode employée n'est pas autorisée sur cette ressource"),
    ("409", "la requête entre en conflit avec l'état de la ressource"),
    ("429", "le client a envoyé trop de requêtes"),
    ("500", "le serveur a rencontré une erreur interne"),
    ("502", "la passerelle a reçu une réponse invalide du serveur amont"),
    ("503", "le service est momentanément indisponible"),
]


def _numeration() -> list:
    questions = []
    significations = colonne(CODES_HTTP, 1)
    codes = colonne(CODES_HTTP, 0)
    for code, signification in CODES_HTTP:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Que signifie le code de réponse HTTP {code} ?",
            f"Que {signification}", [f"Que {autre}" for autre in significations],
        ))
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Quel code de réponse HTTP indique que {signification} ?",
            code, codes,
        ))

    questions += [
        qcm(TECHNIQUE, 1, "Combien de bits un octet comporte-t-il ?",
            "Huit", ["Quatre", "Seize", "Trente-deux"]),
        qcm(TECHNIQUE, 2, "Combien de valeurs un octet peut-il représenter ?",
            "256", ["128", "512", "1024"]),
        qcm(TECHNIQUE, 2, "Quelle est la plus grande valeur d'un octet non signé ?",
            "255", ["127", "256", "512"]),
        qcm(TECHNIQUE, 3, "Que vaut le nombre binaire 1010 en décimal ?",
            "10", ["8", "12", "20"]),
        qcm(TECHNIQUE, 3, "Que vaut le nombre hexadécimal FF en décimal ?",
            "255", ["15", "160", "256"]),
        qcm(TECHNIQUE, 4, "Combien de bits une adresse IPv4 comporte-t-elle ?",
            "32", ["16", "64", "128"]),
        qcm(TECHNIQUE, 4, "Combien de bits une adresse IPv6 comporte-t-elle ?",
            "128", ["32", "48", "64"]),
        qcm(TECHNIQUE, 2, "Quelle est la différence entre une requête GET et une requête POST ?",
            "GET demande une ressource, POST en soumet le contenu au serveur",
            ["GET est chiffrée, POST ne l'est pas",
             "GET s'adresse au client, POST au serveur",
             "GET supprime une ressource, POST la crée"]),
        qcm(TECHNIQUE, 3, "Qu'est-ce qu'une API REST ?",
            "Une interface qui expose des ressources par des adresses et les méthodes HTTP",
            ["Un langage de programmation pour le web",
             "Un format de base de données",
             "Un protocole de transfert de fichiers"]),
        qcm(TECHNIQUE, 2, "Que contient un fichier au format JSON ?",
            "Des données structurées en objets et en listes, lisibles par un programme comme par un humain",
            ["Une image comprimée",
             "Un exécutable compilé",
             "Un document mis en page pour l'impression"]),
    ]
    return questions


# =============================================================================
# 10. Météorologie et balisage — les équipements des autres unités du MIRE
# =============================================================================

# (instrument, grandeur mesurée)
INSTRUMENTS_METEO = [
    ("l'anémomètre", "la vitesse du vent"),
    ("la girouette", "la direction du vent"),
    ("le baromètre", "la pression atmosphérique"),
    ("le thermomètre", "la température de l'air"),
    ("l'hygromètre", "l'humidité de l'air"),
    ("le pluviomètre", "la hauteur de pluie tombée"),
    ("le célomètre", "la hauteur de la base des nuages"),
    ("le transmissomètre", "la portée visuelle de piste"),
    ("l'héliographe", "la durée d'insolation"),
]

# (feu, rôle)
BALISAGE = [
    ("les feux de seuil de piste", "marquer le début de la piste, en vert"),
    ("les feux d'extrémité de piste", "marquer la fin de la piste, en rouge"),
    ("les feux de bord de piste", "délimiter les côtés de la piste"),
    ("les feux d'axe de piste", "matérialiser l'axe de la piste"),
    ("le PAPI", "indiquer visuellement au pilote s'il est sur le plan de descente"),
    ("les feux de voie de circulation", "guider l'aéronef au roulage, en bleu"),
    ("le phare d'aérodrome", "signaler de loin l'emplacement de l'aérodrome"),
    ("les feux d'obstacle", "signaler un obstacle à la navigation, en rouge"),
]


def _meteo_et_balisage() -> list:
    questions = []

    grandeurs = colonne(INSTRUMENTS_METEO, 1)
    instruments = colonne(INSTRUMENTS_METEO, 0)
    for instrument, grandeur in INSTRUMENTS_METEO:
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Que mesure {instrument} ?",
            majuscule(grandeur), [majuscule(g) for g in grandeurs],
        ))
        questions.append(qcm(
            TECHNIQUE, 2,
            f"Quel instrument mesure {grandeur} ?",
            majuscule(instrument), [majuscule(i) for i in instruments],
        ))

    roles = colonne(BALISAGE, 1)
    feux = colonne(BALISAGE, 0)
    for feu, role in BALISAGE:
        questions.append(qcm(
            TECHNIQUE, 3,
            f"À quoi servent {feu} ?" if feu.startswith('les')
            else f"À quoi sert {feu} ?",
            f"À {role}", [f"À {autre}" for autre in roles],
        ))
        questions.append(qcm(
            TECHNIQUE, 3,
            f"Quel élément du balisage sert à {role} ?",
            majuscule(feu), [majuscule(f) for f in feux],
        ))

    questions += [
        vrai_faux(TECHNIQUE, 2,
                  "Les feux de seuil de piste sont verts vus par un aéronef à "
                  "l'atterrissage."),
        vrai_faux(TECHNIQUE, 2,
                  "Les feux de voie de circulation sont rouges.", vrai=False),
        vrai_faux(TECHNIQUE, 3,
                  "Le balisage lumineux doit rester alimenté pendant une "
                  "coupure du réseau."),
        qcm(TECHNIQUE, 3, "Que signalent deux feux blancs et deux feux rouges au PAPI ?",
            "Que l'aéronef est sur le plan de descente",
            ["Que l'aéronef est trop haut",
             "Que l'aéronef est trop bas",
             "Que la piste est fermée"]),
    ]
    return questions


# =============================================================================
# 11. Diagnostic — du symptôme à la cause probable
#
# Les questions précédentes vérifient des connaissances ; celles-ci vérifient
# le réflexe de dépannage, qui est ce que l'unité attend réellement d'un agent
# en poste.
# =============================================================================

# (symptôme, cause à examiner en premier)
DIAGNOSTIC = [
    ("un émetteur présente un rapport d'ondes stationnaires élevé",
     "le câble d'antenne et ses connecteurs"),
    ("un équipement s'arrête sans avoir déclenché d'alarme",
     "son alimentation et sa protection"),
    ("un serveur ne répond plus sur le réseau mais sa façade est allumée",
     "le lien physique et la configuration de l'interface"),
    ("deux machines du même réseau ne se voient pas",
     "le masque de sous-réseau et le VLAN du port"),
    ("l'horodatage des messages diverge d'un centre à l'autre",
     "la synchronisation de l'horloge sur la référence commune"),
    ("une liaison satellite se dégrade par temps de pluie",
     "l'affaiblissement du signal dû aux précipitations"),
    ("un disque d'une grappe RAID 5 est signalé en panne",
     "le remplacement du disque avant qu'un second ne lâche"),
    ("la salle technique chauffe anormalement",
     "la climatisation et la circulation de l'air dans les baies"),
    ("un onduleur bascule sur batterie plusieurs fois par jour",
     "la qualité de l'alimentation en amont"),
    ("un récepteur capte un brouillage sur une fréquence donnée",
     "la recherche de l'émetteur parasite à l'analyseur de spectre"),
]


def _diagnostic() -> list:
    questions = []
    causes = colonne(DIAGNOSTIC, 1)
    symptomes = colonne(DIAGNOSTIC, 0)
    for symptome, cause in DIAGNOSTIC:
        questions.append(qcm(
            TECHNIQUE, 4,
            f"Que faut-il examiner en premier {lorsque(symptome)} ?",
            majuscule(cause), [majuscule(c) for c in causes],
        ))
        questions.append(qcm(
            TECHNIQUE, 5,
            f"Dans quel cas examine-t-on en premier {cause} ?",
            majuscule(lorsque(symptome)),
            [majuscule(lorsque(autre)) for autre in symptomes],
        ))

    questions += [
        vrai_faux(TECHNIQUE, 3,
                  "Devant une panne, on remplace la carte la plus coûteuse en "
                  "premier, pour gagner du temps.", vrai=False),
        vrai_faux(TECHNIQUE, 2,
                  "Un dépannage se termine par un essai de bon fonctionnement "
                  "et par sa consignation."),
        vrai_faux(TECHNIQUE, 3,
                  "Une panne intermittente n'a pas à être signalée tant que "
                  "l'équipement fonctionne.", vrai=False),
        qcm(TECHNIQUE, 3, "Que fait-on avant de déposer une carte dans un équipement sous tension ?",
            "On consigne l'équipement, c'est-à-dire qu'on le met hors tension de façon vérifiée et signalée",
            ["On note le numéro de série de la carte",
             "On prévient le constructeur",
             "On augmente la ventilation de la baie"]),
    ]
    return questions


# =============================================================================
# Assemblage
# =============================================================================

def construire() -> list:
    """La partie « connaissances techniques » de la banque."""
    return (
        _radionavigation()
        + _transpondeur()
        + _reseaux()
        + _systemes()
        + _bases_de_donnees()
        + _securite()
        + _aviation_informatique()
        + _mesures_et_maintenance()
        + _electricite()
        + _numeration()
        + _meteo_et_balisage()
        + _diagnostic()
    )
