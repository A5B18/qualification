/**
 * Fonctions d'appel à l'API, regroupées par module de la conception.
 *
 * LOT 1 : seules les routes du module « comptes » sont couvertes
 * (UC1 à UC5). Les routes des lots 2 à 7 seront ajoutées à leur lot.
 *
 * Routes exposées par le back-end :
 *   /comptes/csrf/                  → dépose le cookie CSRF
 *   /comptes/connexion/             → UC1, ouvre la session
 *   /comptes/deconnexion/           → ferme la session
 *   /comptes/moi/                   → profil de l'utilisateur connecté
 *   /comptes/moi/mot-de-passe/      → changement de mot de passe
 *   /comptes/tableau-de-bord/       → un bloc par rôle détenu
 *   /comptes/utilisateurs/          → UC2, UC3
 *   /comptes/unites/                → UC4
 *   /comptes/roles/                 → libellés des rôles
 *   /comptes/journal-connexions/    → UC5
 */

import type {
    BlocTableauDeBord,
    PageApi,
    Parametre,
    Role,
    TableauDeBord,
    TraceConnexion,
    Unite,
    Utilisateur,
} from '../types'
import api from './client'

export { assurerJetonCsrf, messageErreurApi } from './client'
export type { BlocTableauDeBord, TableauDeBord }

// ─── UC1 — Authentification ──────────────────────────────────────────────────

export const authentificationApi = {
    /** DS01 — saisirIdentifiants(identifiant, motDePasse). */
    connexion: (identifiant: string, motDePasse: string) =>
        api.post<Utilisateur>('/comptes/connexion/', { identifiant, motDePasse }),

    deconnexion: () => api.post('/comptes/deconnexion/'),

    moi: () => api.get<Utilisateur>('/comptes/moi/'),

    modifierMonProfil: (donnees: FormData | Partial<Utilisateur>) =>
        api.patch<Utilisateur>('/comptes/moi/', donnees),

    changerMotDePasse: (ancienMotDePasse: string, nouveauMotDePasse: string) =>
        api.post('/comptes/moi/mot-de-passe/', { ancienMotDePasse, nouveauMotDePasse }),

    tableauDeBord: () => api.get<TableauDeBord>('/comptes/tableau-de-bord/'),
}

// ─── UC2 / UC3 — Comptes et rôles ────────────────────────────────────────────

/**
 * Filtres de pagination, communs à toutes les listes de l'API.
 *
 * `page_size` est borné à 500 côté serveur (`StandardPagination`). Sans lui,
 * l'API sert vingt lignes et l'écran n'a **aucun moyen de savoir qu'il en
 * manque** : plusieurs listes étaient tronquées en silence, et la troncature
 * ne se serait vue qu'à l'usage, le jour où une vingt-et-unième ligne
 * disparaîtrait sans rien dire.
 */
export interface FiltresPage {
    page?: number
    page_size?: number
}

export interface FiltresUtilisateurs {
    recherche?: string
    unite?: number | string
    role?: string
    actif?: 'true' | 'false'
    page?: number
    page_size?: number
}

export const utilisateursApi = {
    lister: (filtres: FiltresUtilisateurs = {}) =>
        api.get<PageApi<Utilisateur>>('/comptes/utilisateurs/', { params: filtres }),

    detail: (id: number) => api.get<Utilisateur>(`/comptes/utilisateurs/${id}/`),

    creer: (donnees: Record<string, unknown>) =>
        api.post<Utilisateur & { motDePasseProvisoire?: string }>(
            '/comptes/utilisateurs/', donnees,
        ),

    modifier: (id: number, donnees: Record<string, unknown>) =>
        api.patch<Utilisateur>(`/comptes/utilisateurs/${id}/`, donnees),

    /** UC3 — cases à cocher des rôles dans la fiche utilisateur. */
    attribuerRoles: (id: number, roles: string[]) =>
        api.put<Utilisateur>(`/comptes/utilisateurs/${id}/roles/`, { roles }),

    desactiver: (id: number) =>
        api.post<Utilisateur>(`/comptes/utilisateurs/${id}/desactiver/`),

    reactiver: (id: number) =>
        api.post<Utilisateur>(`/comptes/utilisateurs/${id}/reactiver/`),

    reinitialiserMotDePasse: (id: number) =>
        api.post<{ motDePasseProvisoire: string }>(
            `/comptes/utilisateurs/${id}/reinitialiser-mot-de-passe/`,
        ),
}

// ─── UC4 — Unités ────────────────────────────────────────────────────────────

export const unitesApi = {
    lister: (filtres: FiltresPage = {}) =>
        api.get<PageApi<Unite>>('/comptes/unites/', { params: filtres }),
    detail: (id: number) => api.get<Unite>(`/comptes/unites/${id}/`),
    creer: (donnees: Partial<Unite>) => api.post<Unite>('/comptes/unites/', donnees),
    modifier: (id: number, donnees: Partial<Unite>) =>
        api.patch<Unite>(`/comptes/unites/${id}/`, donnees),
    supprimer: (id: number) => api.delete(`/comptes/unites/${id}/`),
}

export const rolesApi = {
    lister: () => api.get<Role[]>('/comptes/roles/'),
}

// ─── UC5 — Journal des connexions ────────────────────────────────────────────

export interface FiltresJournal {
    utilisateur?: number | string
    resultat?: 'succes' | 'echec'
    depuis?: string
    jusqua?: string
    page?: number
    page_size?: number
}

export const journalApi = {
    lister: (filtres: FiltresJournal = {}) =>
        api.get<PageApi<TraceConnexion>>('/comptes/journal-connexions/', { params: filtres }),
}

// ─── Paramétrage de l'application ─────────────────────────────────────

/**
 * Réservé à l'administrateur : le serveur refuse ces appels à tout autre
 * rôle. Les valeurs circulent en chaîne de caractères — le seuil de réussite
 * est décimal, et un nombre flottant JavaScript l'arrondirait.
 */
export const parametresApi = {
    lister: () => api.get<{ resultats: Parametre[] }>('/comptes/parametres/'),
    regler: (parametres: Record<string, string>) =>
        api.put<{ resultats: Parametre[] }>('/comptes/parametres/', { parametres }),
    reinitialiser: (cle: string) =>
        api.delete<{ resultats: Parametre[] }>('/comptes/parametres/', { params: { cle } }),
}

export default api

// =============================================================================
// Module « parcours » (lot 2) — UC6 a UC12, UC26
// =============================================================================

import type {
    EnumerationsParcours,
    Formation,
    Mentorat,
    PeriodeEssai,
    PieceDossier,
    Qualification,
    ResumeParcours,
} from '../types'

/** UC6, UC7 — periode d'essai (DS02). */
export const periodesEssaiApi = {
    lister: (
        filtres: { agent?: number; page?: number; page_size?: number } = {},
    ) =>
        api.get<PageApi<PeriodeEssai>>('/parcours/periodes-essai/', { params: filtres }),

    detail: (id: number) => api.get<PeriodeEssai>(`/parcours/periodes-essai/${id}/`),

    /** DS02 — creerPeriodeEssai(idAgent, dateDebut) ; RG1 calcule la fin. */
    creer: (agent: number, dateDebut: string) =>
        api.post<PeriodeEssai>('/parcours/periodes-essai/', { agent, dateDebut }),

    /** UC7 — RG2 : refus si deja renouvelee, concluante ou contrat rompu. */
    renouveler: (id: number) =>
        api.post<PeriodeEssai>(`/parcours/periodes-essai/${id}/renouveler/`),

    /** RG7 — rupture du contrat pendant l'essai. */
    rompre: (id: number) =>
        api.post<PeriodeEssai>(`/parcours/periodes-essai/${id}/rompre/`),

    enregistrerResultat: (
        id: number,
        donnees: { note: string; avisChefUnite?: string; avisMentor?: string },
    ) => api.post<PeriodeEssai>(`/parcours/periodes-essai/${id}/enregistrer-resultat/`, donnees),

    /** RG3 — periodes dont l'evaluation est due (J-14). */
    aEvaluer: () =>
        api.get<{ count: number; results: PeriodeEssai[] }>(
            '/parcours/periodes-essai/a-evaluer/',
        ),
}

/** UC8, UC9 — mentorat (DS03, DS04). */
export const mentoratsApi = {
    lister: (filtres: { agent?: number } & FiltresPage = {}) =>
        api.get<PageApi<Mentorat>>('/parcours/mentorats/', { params: filtres }),

    detail: (id: number) => api.get<Mentorat>(`/parcours/mentorats/${id}/`),

    /** DS03 — listerParRole("Mentor"). */
    mentorsDisponibles: () =>
        api.get<{ id: number; matricule: string; nomComplet: string; unite: string | null }[]>(
            '/parcours/mentorats/mentors-disponibles/',
        ),

    /** DS03 — affecterMentor(idAgent, idMentor, dateDebut) ; RG8 et RG19. */
    affecter: (donnees: {
        agent: number; mentor: number; dateDebut: string; objectifs: string
    }) => api.post<Mentorat>('/parcours/mentorats/affecter/', donnees),

    /** DS04 — enregistrerEvaluation(note, appreciation) ; RG5. */
    evaluer: (id: number, donnees: { note: string; appreciation?: string }) =>
        api.post<Mentorat>(`/parcours/mentorats/${id}/evaluer/`, donnees),

    modifier: (id: number, donnees: Partial<Mentorat>) =>
        api.patch<Mentorat>(`/parcours/mentorats/${id}/`, donnees),
}

/** UC10, UC11 — formations et stages (DS05, DS06). */
export const formationsApi = {
    lister: (
        filtres: {
            agent?: number; type?: string; page?: number; page_size?: number
        } = {},
    ) =>
        api.get<PageApi<Formation>>('/parcours/formations/', { params: filtres }),

    detail: (id: number) => api.get<Formation>(`/parcours/formations/${id}/`),

    creer: (donnees: Record<string, unknown>) =>
        api.post<Formation>('/parcours/formations/', donnees),

    modifier: (id: number, donnees: Record<string, unknown>) =>
        api.patch<Formation>(`/parcours/formations/${id}/`, donnees),

    supprimer: (id: number) => api.delete(`/parcours/formations/${id}/`),

    /** UC11 — DS06 : si admis et qualifiante, cree la Qualification (RG20). */
    enregistrerResultat: (
        id: number,
        donnees: { resultat: boolean; dateObtention?: string },
    ) => api.post<{ formation: Formation; qualification: Qualification | null }>(
        `/parcours/formations/${id}/enregistrer-resultat/`, donnees,
    ),
}

/** UC12 — echeances de maintien (DS17, RG20). */
export const qualificationsApi = {
    lister: (filtres: FiltresPage = {}) =>
        api.get<PageApi<Qualification>>('/parcours/qualifications/', { params: filtres }),

    /** RG20 — echeances a moins de 3 mois. */
    echeances: () =>
        api.get<{ count: number; results: Qualification[] }>(
            '/parcours/qualifications/echeances/',
        ),
}

/** UC26 — pieces du dossier (DS14, RG24). */
export const piecesDossierApi = {
    lister: (filtres: { agent?: number } & FiltresPage = {}) =>
        api.get<PageApi<PieceDossier>>('/parcours/pieces-dossier/', { params: filtres }),

    /** DS14 — deposerPiece(typePiece, fichier) ; RG24 : 5 Mo au plus. */
    deposer: (donnees: FormData) =>
        api.post<PieceDossier>('/parcours/pieces-dossier/', donnees),

    retirer: (id: number) => api.delete(`/parcours/pieces-dossier/${id}/`),
}

/** RG14 — etape du parcours, deduite des donnees. */
export const parcoursApi = {
    resume: (agentId?: number) =>
        api.get<ResumeParcours>(
            agentId ? `/parcours/resume/${agentId}/` : '/parcours/resume/',
        ),
    enumerations: () => api.get<EnumerationsParcours>('/parcours/enumerations/'),
}

// =============================================================================
// Module « evaluations » (lot 3) — UC13, UC14
// =============================================================================

import type {
    EnumerationsEvaluations,
    Evaluation,
    PropositionSaisie,
    Question,
    StatistiquesBanque,
    TypeEvaluation,
    TypeQuestion,
} from '../types'

export interface FiltresQuestions {
    recherche?: string
    type?: TypeQuestion
    difficulte?: number
    /** 'true' (defaut cote serveur), 'false' ou 'toutes'. */
    active?: 'true' | 'false' | 'toutes'
    page?: number
    page_size?: number
}

/** UC13 — banque de questions (DS07). */
export const questionsApi = {
    lister: (filtres: FiltresQuestions = {}) =>
        api.get<PageApi<Question>>('/evaluations/questions/', { params: filtres }),

    detail: (id: number) => api.get<Question>(`/evaluations/questions/${id}/`),

    creer: (donnees: {
        enonce: string; type: TypeQuestion; difficulte: number
        points?: number; propositions: PropositionSaisie[]
    }) => api.post<Question>('/evaluations/questions/', donnees),

    /**
     * RG11 — si la question a deja servi, le serveur cree une nouvelle version
     * et desactive l'ancienne ; la reponse porte `nouvelleVersionCreee`.
     */
    modifier: (id: number, donnees: {
        enonce: string; type: TypeQuestion; difficulte: number
        points?: number; propositions: PropositionSaisie[]
    }) => api.put<Question>(`/evaluations/questions/${id}/`, donnees),

    desactiver: (id: number) =>
        api.post<Question>(`/evaluations/questions/${id}/desactiver/`),

    reactiver: (id: number) =>
        api.post<Question>(`/evaluations/questions/${id}/reactiver/`),

    /** Etat de la banque, pour savoir si un tirage est possible (RG21). */
    statistiques: () =>
        api.get<StatistiquesBanque>('/evaluations/questions/statistiques/'),

    enumerations: () =>
        api.get<EnumerationsEvaluations>('/evaluations/enumerations/'),
}

/** UC14 — generation d'une evaluation (DS08). */
export const evaluationsApi = {
    lister: (filtres: { type?: TypeEvaluation } & FiltresPage = {}) =>
        api.get<PageApi<Evaluation>>('/evaluations/evaluations/', { params: filtres }),

    detail: (id: number) => api.get<Evaluation>(`/evaluations/evaluations/${id}/`),

    /** RG21 — un tirage impossible renvoie 400 et ne cree aucune evaluation. */
    generer: (donnees: {
        type: TypeEvaluation
        nombreQuestions: number
        difficulte?: number | null
        dateHeureDebut: string
        dateHeureFin: string
        intitule?: string
        dureeMinutes?: number
    }) => api.post<Evaluation>('/evaluations/evaluations/generer/', donnees),

    /** RG23 et RG18 — l'evaluation est-elle accessible, et deja composee ? */
    ouverte: (id: number) =>
        api.get<{
            ouverte: boolean; etat: string
            dateHeureDebut: string; dateHeureFin: string; dejaCompose: boolean
        }>(`/evaluations/evaluations/${id}/ouverte/`),
}

// =============================================================================
// Copies et corrections (lot 4) — UC15 a UC18
// =============================================================================

import type {
    AvisCorrection,
    CopieAgent,
    CopieCorrection,
    DetailCopie,
    SujetComposition,
} from '../types'

/** Reponses en cours de saisie : {idQuestion: [idProposition, ...]}. */
export type ReponsesSaisies = Record<string, number[]>

/** UC15 — composition (DS09). */
export const compositionApi = {
    /** Ouvre le sujet. Refuse hors creneau (RG23) ou si deja compose (RG18). */
    ouvrir: (evaluationId: number) =>
        api.get<SujetComposition>(`/evaluations/composition/${evaluationId}/`),

    /** RG23 — sauvegarde periodique des reponses. */
    enregistrer: (evaluationId: number, reponses: ReponsesSaisies) =>
        api.post<{ reponsesEnregistrees: number }>(
            `/evaluations/composition/${evaluationId}/`, { reponses },
        ),

    /** Soumet la copie ; la correction automatique suit immediatement. */
    soumettre: (evaluationId: number, reponses: ReponsesSaisies) =>
        api.put<{ copie: CopieAgent; message: string }>(
            `/evaluations/composition/${evaluationId}/`, { reponses },
        ),
}

/** UC16, UC17, UC18 — copies. */
export const copiesApi = {
    lister: (
        filtres: {
            agent?: number; statut?: string; evaluation?: number
        } & FiltresPage = {},
    ) =>
        api.get<PageApi<CopieAgent | CopieCorrection>>(
            '/evaluations/copies/', { params: filtres },
        ),

    /** UC18 — copies validees de l'agent connecte (RG16). */
    mesNotes: () =>
        api.get<{ count: number; results: CopieAgent[] }>(
            '/evaluations/copies/mes-notes/',
        ),

    /** DS10 — getDetails() : reponses et note provisoire. */
    details: (id: number) =>
        api.get<DetailCopie>(`/evaluations/copies/${id}/details/`),

    /** Relance la correction automatique d'une copie soumise. */
    corriger: (id: number) =>
        api.post<{ noteProvisoire: string; copie: CopieCorrection }>(
            `/evaluations/copies/${id}/corriger/`,
        ),

    /** UC16 — DS10 : valider(note, evaluateur). Note vide = note provisoire. */
    valider: (id: number, note?: string | null) =>
        api.post<CopieCorrection>(
            `/evaluations/copies/${id}/valider/`, note ? { note } : {},
        ),

    /** UC17 — DS11 : donnerAvis(idCopie, commentaire). */
    lireAvis: (id: number) =>
        api.get<AvisCorrection[]>(`/evaluations/copies/${id}/avis/`),

    /**
     * UC18 — telecharge la copie corrigee, editee en PDF a la demande.
     *
     * Le serveur refuse tant que la correction n'est pas validee : avant
     * cela la note n'est pas definitive (RG16).
     */
    telecharger: (id: number) =>
        telechargerFichier(`/evaluations/copies/${id}/telecharger/`),

    donnerAvis: (id: number, commentaire: string) =>
        api.post<AvisCorrection>(`/evaluations/copies/${id}/avis/`, { commentaire }),
}

// =============================================================================
// Module « cours » (lot 5) — UC19, UC20
// =============================================================================

import type {
    CarnetARCEP,
    CarnetDetail,
    ContenuDocument,
    Cours,
    Document,
    ElementCarnet,
    EnumerationsDocuments,
    GroupeCours,
    ResultatAjoutElement,
    StatutDocument,
    TypeDocument,
} from '../types'

/**
 * Telecharge un fichier servi par l'API derriere un controle d'acces.
 *
 * Le fichier ne passe pas par MEDIA_URL : la vue verifie d'abord le statut
 * (RG17) et le role. On le recupere donc en « blob », avec le cookie de
 * session, puis on declenche l'enregistrement cote navigateur.
 */
export async function telechargerFichier(chemin: string, nomPropose?: string) {
    const reponse = await api.get<Blob>(chemin, { responseType: 'blob' })

    // Le nom du fichier est annonce par l'en-tete Content-Disposition.
    const entete = String(reponse.headers['content-disposition'] ?? '')
    const trouve = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(entete)
    const nom = nomPropose ?? (trouve ? decodeURIComponent(trouve[1]) : 'document.pdf')

    const url = URL.createObjectURL(reponse.data)
    const lien = document.createElement('a')
    lien.href = url
    lien.download = nom
    document.body.appendChild(lien)
    lien.click()
    lien.remove()
    URL.revokeObjectURL(url)
    return nom
}

export interface FiltresCours {
    theme?: string
    recherche?: string
    page?: number
}

/** UC19 — deposer un cours (DS18) ; UC20 — consulter les cours. */
export const coursApi = {
    lister: (filtres: FiltresCours & FiltresPage = {}) =>
        api.get<PageApi<Cours>>('/cours/', { params: filtres }),

    detail: (id: number) => api.get<Cours>(`/cours/${id}/`),

    /** RG24 — un fichier de plus de 5 Mo est refuse par le serveur. */
    deposer: (donnees: FormData) => api.post<Cours>('/cours/', donnees),

    modifier: (id: number, donnees: FormData | Partial<Cours>) =>
        api.patch<Cours>(`/cours/${id}/`, donnees),

    retirer: (id: number) => api.delete(`/cours/${id}/`),

    /** Themes existants, pour le filtre de l'ecran de consultation. */
    themes: () => api.get<string[]>('/cours/themes/'),

    /** UC20 — cours regroupes par theme. */
    parTheme: () => api.get<GroupeCours[]>('/cours/par-theme/'),

    /**
     * UC20 — telecharge le support.
     *
     * Le fichier ne passe pas par MEDIA_URL : ce chemin n'est pas expose en
     * exploitation. Il transite par la vue, qui controle le droit d'acces
     * (un brouillon n'est atteignable que par son instructeur).
     */
    telecharger: (id: number, nomPropose?: string) =>
        telechargerFichier(`/cours/${id}/telecharger/`, nomPropose),
}

// =============================================================================
// Module « documents » (lot 6) — UC21, UC22, UC25
// =============================================================================

export interface FiltresDocuments {
    statut?: StatutDocument
    type?: TypeDocument
    page?: number
}

/** UC21, UC22, UC25 — production, validation et telechargement. */
export const documentsApi = {
    lister: (filtres: FiltresDocuments & FiltresPage = {}) =>
        api.get<PageApi<Document>>('/documents/', { params: filtres }),

    detail: (id: number) => api.get<Document>(`/documents/${id}/`),

    /** UC21 — DS12 : demanderRapport(idSource) puis produireFichier(). */
    produire: (donnees: {
        type: TypeDocument
        periodeEssai?: number
        mentorat?: number
        formation?: number
    }) => api.post<Document>('/documents/produire/', donnees),

    /** Regenere le PDF apres correction des donnees source. */
    regenerer: (id: number) => api.post<Document>(`/documents/${id}/regenerer/`),

    /** DS13 — getContenu() : apercu avant decision. */
    contenu: (id: number) => api.get<ContenuDocument>(`/documents/${id}/contenu/`),

    /** UC22 — DS13 : traiterDecision(idDocument, decision, motif). */
    decider: (id: number, decision: 'valider' | 'rejeter', motif?: string) =>
        api.post<Document>(`/documents/${id}/decider/`, { decision, motif }),

    /** UC25 — RG17 : refuse si le document n'est pas valide. */
    telecharger: (id: number) =>
        telechargerFichier(`/documents/${id}/telecharger/`),

    enumerations: () =>
        api.get<EnumerationsDocuments>('/documents/enumerations/'),
}

// =============================================================================
// Module « carnet » (lot 7) — UC23, UC24
// =============================================================================

/** UC23, UC24 — carnet ARCEP. */
export const carnetApi = {
    lister: (
        filtres: { agent?: number; valide?: 'true' | 'false' } & FiltresPage = {},
    ) =>
        api.get<PageApi<CarnetARCEP>>('/carnet/carnets/', { params: filtres }),

    detail: (id: number) => api.get<CarnetDetail>(`/carnet/carnets/${id}/`),

    /** Le carnet de l'agent connecte, ouvert au besoin (RG10). */
    mien: () => api.get<CarnetDetail>('/carnet/carnets/mien/'),

    /** UC23 — DS15 : ajouterElement(date, nature, description). */
    ajouterElement: (donnees: {
        date: string
        nature: string
        description?: string
        dureeHeures?: string | number
        /** Reserve a l'encadrement : consigner pour un agent de son unite. */
        agent?: number
    }) => api.post<ResultatAjoutElement>('/carnet/carnets/elements/', donnees),

    /** DS16 — getElements(). */
    elements: (id: number) =>
        api.get<{ count: number; results: ElementCarnet[] }>(
            `/carnet/carnets/${id}/elements/`,
        ),

    /** UC24 — DS16 : valider(chefUnite, date). Reserve au chef d'unite. */
    valider: (id: number) =>
        api.post<CarnetDetail>(`/carnet/carnets/${id}/valider/`),

    /** UC24 — edition du carnet validE, pour impression et signature. */
    telecharger: (id: number) =>
        telechargerFichier(`/carnet/carnets/${id}/telecharger/`),

    /** Correction d'une saisie, refusee des que le carnet est vise. */
    corrigerElement: (id: number, donnees: Partial<ElementCarnet>) =>
        api.patch<ElementCarnet>(`/carnet/elements/${id}/`, donnees),

    supprimerElement: (id: number) => api.delete(`/carnet/elements/${id}/`),
}
