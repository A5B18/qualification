/**
 * Types de l'application de suivi des agents QIP.
 *
 * Les noms reprennent ceux du diagramme de classes (section 4 du dossier).
 * LOT 1 : seuls les types du module « comptes » sont définis ; ceux des lots
 * 2 à 7 seront ajoutés à leur lot.
 */

// ─── Rôles (section 3) ───────────────────────────────────────────────────────

/** Les 7 rôles concrets stockés dans la table Role. */
export type LibelleRole =
    | 'administrateur'
    | 'agent'
    | 'mentor'
    | 'evaluateur'
    | 'instructeur'
    | 'chefUnite'
    | 'responsable'

export const INTITULES_ROLES: Record<LibelleRole, string> = {
    administrateur: 'Administrateur',
    agent: 'Agent',
    mentor: 'Mentor',
    evaluateur: 'Évaluateur',
    instructeur: 'Instructeur',
    chefUnite: "Chef d'unité",
    responsable: 'Responsable',
}

/**
 * « Approbateur » est un rôle **abstrait** : le chef d'unité et le responsable
 * en héritent tous les droits. Il n'est jamais stocké en base.
 */
export const ROLES_APPROBATEUR: LibelleRole[] = ['chefUnite', 'responsable']

export interface Role {
    id: number
    libelle: LibelleRole
    intitule: string
}

// ─── Unite ───────────────────────────────────────────────────────────────────

export interface Unite {
    id: number
    code: string
    libelle: string
    localisation?: string
    pays?: string
    description?: string
    active?: boolean
    nombreAgents?: number
}

// ─── Utilisateur ─────────────────────────────────────────────────────────────

export interface Utilisateur {
    id: number
    matricule: string
    identifiant: string
    nom: string
    prenom: string
    nomComplet: string
    email: string
    telephone?: string
    photo?: string | null
    dateRecrutement?: string | null
    /** RG13 — un agent appartient à une seule unité. */
    unite: Unite | null
    /** RG22 — un utilisateur peut cumuler plusieurs rôles. */
    roles: LibelleRole[]
    actif: boolean
    dateCreation?: string
    /** Présents sur /comptes/moi/ uniquement. */
    estAdministrateur?: boolean
    estApprobateur?: boolean
}

// ─── Tableau de bord (UC1) ───────────────────────────────────────────────────

export interface IndicateurTableauDeBord {
    libelle: string
    valeur: number | string
}

export interface BlocTableauDeBord {
    role: LibelleRole
    titre: string
    description: string
    chemin: string
    indicateurs: IndicateurTableauDeBord[]
}

export interface TableauDeBord {
    utilisateur: Utilisateur
    blocs: BlocTableauDeBord[]
}

// ─── Journal des connexions (UC5) ────────────────────────────────────────────

export type ResultatConnexion = 'succes' | 'echec'

export interface TraceConnexion {
    id: number
    utilisateur: number | null
    utilisateurMatricule: string | null
    utilisateurNom: string | null
    identifiantSaisi: string
    resultat: ResultatConnexion
    adresseIP: string | null
    navigateur: string
    dateHeure: string
}

// ─── Pagination de l'API ─────────────────────────────────────────────────────

export interface PageApi<T> {
    count: number
    next: string | null
    previous: string | null
    results: T[]
}

// ─── Module « parcours » (lot 2) ─────────────────────────────────────────────

export type TypeFormation =
    | 'prequalification'
    | 'stageQualifiant'
    | 'stageNonQualifiant'
    | 'maintien'

export type EtatPeriodeEssai =
    | 'enCours'
    | 'concluante'
    | 'nonConcluante'
    | 'contratRompu'

export type EtapeParcours =
    | 'recrute' | 'essai' | 'essaiNonConcluant' | 'contratRompu'
    | 'mentorat' | 'formation' | 'qualifie' | 'maintienEchu'

/** Identite minimale d'un agent, telle que l'API la renvoie dans les listes. */
export interface AgentResume {
    id: number
    matricule: string
    nomComplet: string
    unite: string | null
}

/** UC6, UC7 — periode d'essai (RG1, RG2, RG7). */
export interface PeriodeEssai {
    id: number
    agent: number
    agentDetail: AgentResume | null
    dateDebut: string
    /** RG1 — calculee : debut + 3 mois. Lecture seule. */
    dateFin: string
    nombreRenouvellements: number
    concluante: boolean | null
    contratRompu: boolean
    note: string | null
    dateFinReelle: string | null
    avisChefUnite: string
    avisMentor: string
    evaluePar: number | null
    evaluateurDetail: AgentResume | null
    etat: EtatPeriodeEssai
    libelleEtat: string
    /** RG2 — le bouton « Renouveler » ne s'affiche que si c'est vrai. */
    renouvelable: boolean
    /** RG3 — date de fin moins 14 jours. */
    dateEvaluationPrevue: string
    evaluationAFaire: boolean
    joursAvantEvaluation: number
}

/** UC8, UC9 — mentorat (RG8, RG19, RG5). */
export interface Mentorat {
    id: number
    mentore: number
    mentoreDetail: AgentResume | null
    mentor: number
    mentorDetail: AgentResume | null
    dateDebut: string
    dateFin: string | null
    objectifs: string
    observations: string
    note: string | null
    appreciation: string
    reussi: boolean | null
    enCours: boolean
    chefUnite: number | null
}

/** UC10, UC11 — formation ou stage. */
export interface Formation {
    id: number
    agent: number
    agentDetail: AgentResume | null
    type: TypeFormation
    libelleType: string
    intitule: string
    dateDebut: string
    dateFin: string | null
    resultat: boolean | null
    lieu: string
    compteRendu: string
    specialite: number | null
    estQualifiante: boolean
    qualificationId: number | null
}

/** UC11, UC12 — qualification et echeance de maintien (RG20). */
export interface Qualification {
    id: number
    formation: number
    intituleFormation: string
    agentDetail: AgentResume | null
    dateObtention: string
    /** RG20 — calculee : obtention + 2 ans. Lecture seule. */
    dateEcheanceMaintien: string
    dateDebutAlerte: string
    enAlerte: boolean
    echue: boolean
    joursAvantEcheance: number
}

/** UC26 — piece du dossier (RG24 : 5 Mo au plus). */
export interface PieceDossier {
    id: number
    agent: number
    agentDetail: AgentResume | null
    typePiece: string
    libelleType: string
    nomFichier: string
    tailleFichier: number | null
    /**
     * Adresse de téléchargement contrôlée par l'API.
     *
     * Le champ `fichier` n'est plus renvoyé : son chemin sous `/media/` était
     * un lien que rien ne gardait. Il reste accepté à l'envoi (dépôt), mais
     * la lecture passe par cette adresse, qui applique RG15.
     */
    urlTelechargement: string | null
    dateDepot: string
}

export interface ValeurEnumeration {
    valeur: string
    libelle: string
}

export interface EnumerationsParcours {
    typesFormation: ValeurEnumeration[]
    typesPiece: ValeurEnumeration[]
    etatsPeriodeEssai: ValeurEnumeration[]
}

/** RG14 — l'etape se deduit des donnees, elle n'est jamais stockee. */
export interface ResumeParcours {
    etape: EtapeParcours
    libelleEtape: string
    periodeEssai: Record<string, unknown> | null
    mentoratEnCours: Record<string, unknown> | null
    nombreFormations: number
    qualification: {
        id: number
        dateObtention: string
        dateEcheanceMaintien: string
        enAlerte: boolean
        echue: boolean
        joursAvantEcheance: number
    } | null
}

/** RG24 — taille maximale d'un fichier depose, en octets. */
export const TAILLE_MAX_FICHIER = 5 * 1024 * 1024

// ─── Module « evaluations » (lot 3) ──────────────────────────────────────────

/** RG4 — les trois parties de l'evaluation d'essai. */
export type TypeQuestion = 'generalites' | 'technique' | 'unite'

export type TypeEvaluation = 'essai' | 'mentorat' | 'qualification' | 'maintien'

export interface Proposition {
    id: number
    texte: string
    estCorrecte: boolean
}

/** UC13 — question de la banque (RG11 : difficulte 1 a 5, versions). */
export interface Question {
    id: number
    enonce: string
    type: TypeQuestion
    libelleType: string
    difficulte: number
    /** RG11 — incrementee quand une question deja utilisee est modifiee. */
    version: number
    active: boolean
    points: number
    propositions: Proposition[]
    concepteur: number
    concepteurDetail: AgentResume | null
    /** Vrai si la question figure dans une evaluation ou a recu une reponse. */
    estUtilisee: boolean
    estCorrigeable: boolean
    nombreEvaluations: number
    archiveOrigine: Record<string, unknown> | null
    dateCreation: string
    /** Presents dans la reponse a une modification (RG11). */
    nouvelleVersionCreee?: boolean
    versionPrecedente?: number
}

export interface PropositionSaisie {
    texte: string
    estCorrecte: boolean
}

/** UC14 — evaluation generee (RG23 : ouverte entre debut et fin). */
export interface Evaluation {
    id: number
    type: TypeEvaluation
    libelleType: string
    intitule: string
    dateHeureDebut: string
    dateHeureFin: string
    dureeMinutes: number
    nombreQuestions: number
    concepteur: number
    concepteurDetail: AgentResume | null
    ouverte: boolean
    libelleEtat: string
    estAVenir: boolean
    estClose: boolean
    /** RG4 — nombre de questions de chaque partie. */
    repartitionParType: Record<string, number>
    nombreCopies: number
    statutHerite: string
    dateCreation: string
    /** Present sur le detail et apres generation. */
    questions?: Question[]
}

export interface StatistiquesBanque {
    totalActives: number
    totalInactives: number
    parType: Record<string, { libelle: string; total: number }>
    parDifficulte: Record<string, number>
}

export interface EnumerationsEvaluations {
    typesQuestion: ValeurEnumeration[]
    typesEvaluation: ValeurEnumeration[]
    difficultes: { valeur: number; libelle: string }[]
}

// ─── Copies et corrections (lot 4) ───────────────────────────────────────────

export type StatutCopie = 'enCours' | 'soumise' | 'corrigee' | 'validee'

/** Proposition telle que l'agent la voit : sans `estCorrecte`. */
export interface PropositionSujet {
    id: number
    texte: string
}

export interface QuestionSujet {
    id: number
    enonce: string
    type: TypeQuestion
    libelleType: string
    difficulte: number
    points: number
    propositions: PropositionSujet[]
}

export interface ReponseSujet {
    question: number
    propositionsChoisies: number[]
}

/** UC15 — sujet ouvert par l'agent (DS09). */
export interface SujetComposition {
    evaluation: Evaluation
    copie: CopieAgent
    questions: QuestionSujet[]
    reponses: ReponseSujet[]
    dateHeureFin: string
    /** RG23 — alimente le compte a rebours. */
    secondesRestantes: number
}

/**
 * UC18 — copie vue par l'agent.
 * RG16 : `note` reste nulle tant que la copie n'est pas validee, et la note
 * provisoire ne lui est jamais communiquee.
 */
export interface CopieAgent {
    id: number
    evaluation: number
    evaluationDetail: {
        id: number; type: TypeEvaluation; libelleType: string; intitule: string
    }
    agent: number
    agentDetail: AgentResume | null
    statut: StatutCopie
    libelleStatut: string
    dateSoumission: string | null
    note: string | null
    reussi: boolean | null
    dateDebut: string
    /** UC18 — seule une copie validee s'edite en PDF (RG16). */
    telechargeable: boolean
}

/** UC16, UC17 — copie vue par l'evaluateur ou l'approbateur. */
export interface CopieCorrection extends Omit<CopieAgent, 'note'> {
    noteProvisoire: string | null
    noteFinale: string | null
    correcteur: number | null
    correcteurDetail: AgentResume | null
    dateCorrection: string | null
    estModifiable: boolean
    nombreAvis: number
}

/** DS10 — detail d'une copie pour le correcteur. */
export interface DetailCopie {
    id: number
    agent: Record<string, unknown>
    evaluation: { id: number; type: string; intitule: string }
    statut: StatutCopie
    dateSoumission: string | null
    noteProvisoire: string | null
    noteFinale: string | null
    reussi: boolean | null
    reponses: {
        question: string
        propositionsChoisies: string[]
        propositionsAttendues: string[]
        correcte: boolean
    }[]
}

export interface AvisCorrection {
    id: number
    copie: number
    approbateur: number
    approbateurDetail: AgentResume | null
    commentaire: string
    date: string
}

// =============================================================================
// Module « cours » (lot 5) — UC19, UC20
// =============================================================================

/** Support de cours déposé par un instructeur (DS18). */
export interface Cours {
    id: number
    titre: string
    /** Thème de regroupement : il structure l'écran de consultation (UC20). */
    theme: string
    nomFichier: string | null
    tailleFichier: number | null
    /** UC20 — vrai si le support porte un fichier a servir. */
    telechargeable: boolean
    /**
     * Adresse de téléchargement contrôlée par l'API.
     *
     * Le champ `fichier` n'est plus renvoyé : son chemin sous `/media/` était
     * un lien que rien ne gardait, y compris pour un support en brouillon.
     * Il reste accepté à l'envoi (dépôt).
     */
    urlTelechargement: string | null
    /** Hors conception, conservé : texte d'accompagnement du support. */
    contenu: string
    ordre: number
    publie: boolean
    instructeur: number | null
    instructeurDetail: AgentResume | null
    datePublication: string
}

/** UC20 — cours regroupés par thème. */
export interface GroupeCours {
    theme: string
    cours: Cours[]
}

// =============================================================================
// Module « documents » (lot 6) — UC21, UC22, UC25
// =============================================================================

export type TypeDocument =
    | 'rapportPeriodeEssai'
    | 'bordereauEnvoi'
    | 'rapportMentorat'

export type StatutDocument = 'enAttente' | 'valide' | 'rejete'

/** Document produit puis validé (figure D7). */
export interface Document {
    id: number
    type: TypeDocument
    libelleType: string
    statut: StatutDocument
    libelleStatut: string
    dateGeneration: string
    fichier: string | null
    motifRejet: string
    periodeEssai: number | null
    mentorat: number | null
    formation: number | null
    sourceLibelle: string
    agentDetail: AgentResume | null
    approbateur: number | null
    approbateurDetail: AgentResume | null
    producteur: number | null
    producteurDetail: AgentResume | null
    dateDecision: string | null
    /** RG17 — vrai seulement si le document est validé et porte un fichier. */
    televersable: boolean
}

/** DS13 — getContenu() : aperçu présenté avant la décision. */
export interface ContenuDocument {
    type: TypeDocument
    libelleType: string
    statut: StatutDocument
    libelleStatut: string
    dateGeneration: string
    agent: Record<string, unknown> | null
    organisme: string
    service: string
    sections: {
        titre: string
        lignes?: [string, string][]
        paragraphes?: [string, string][]
    }[]
}

export interface EnumerationsDocuments {
    typesDocument: ValeurEnumeration[]
    statutsDocument: ValeurEnumeration[]
}

/** Chaque type de document se rattache à une source précise. */
export const SOURCE_PAR_TYPE_DOCUMENT: Record<
    TypeDocument,
    'periodeEssai' | 'mentorat' | 'formation'
> = {
    rapportPeriodeEssai: 'periodeEssai',
    rapportMentorat: 'mentorat',
    bordereauEnvoi: 'formation',
}

// =============================================================================
// Module « carnet » (lot 7) — UC23, UC24
// =============================================================================

/** Élément consigné dans le carnet ARCEP (DS15). */
export interface ElementCarnet {
    id: number
    carnet: number
    date: string
    nature: string
    description: string
    /** Hors conception, conservé de l'existant. */
    dureeHeures: string
    dateCreation: string
}

/**
 * Carnet ARCEP d'un agent.
 *
 * RG10 — un seul carnet par agent, validé par le chef d'unité ; `valide`
 * repasse à faux dès qu'un élément est ajouté.
 */
export interface CarnetARCEP {
    id: number
    agent: number
    agentDetail: AgentResume | null
    dateOuverture: string
    valide: boolean
    libelleEtat: string
    dateValidation: string | null
    chefUnite: number | null
    chefUniteDetail: AgentResume | null
    nombreElements: number
    totalHeures: number
    /** Seul un carnet validé est téléchargeable (UC24). */
    televersable: boolean
    actif: boolean
    /** Visas périodiques d'avant le lot 7, conservés. */
    archiveSignatures: {
        debutPeriode: string
        finPeriode: string
        commentaire: string
        chefUnite: number | null
        signeLe: string | null
    }[] | null
}

export interface CarnetDetail extends CarnetARCEP {
    elements: ElementCarnet[]
}

/** Réponse de l'ajout d'un élément : RG10 signale la relance du visa. */
export interface ResultatAjoutElement {
    element: ElementCarnet
    carnet: CarnetARCEP
    validationRelancee: boolean
}


// =============================================================================
// Paramétrage de l'application
// =============================================================================

/**
 * Une valeur métier réglable par l'administrateur.
 *
 * Les nombres voyagent en chaîne : le seuil de réussite est décimal, et le
 * convertir en `number` lui ferait perdre sa précision au passage.
 */
export interface Parametre {
    cle: string
    libelle: string
    aide: string
    unite: string
    valeur: string
    defaut: string
    minimum: string
    maximum: string
    decimal: boolean
    /** Vrai si la valeur a été réglée, et s'écarte donc peut-être du défaut. */
    personnalise: boolean
    dateModification: string | null
    modifiePar: string | null
}
