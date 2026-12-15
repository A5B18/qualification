/**
 * Les rubriques du menu, et la façon d'y retrouver son chemin.
 *
 * La liste vivait dans `Layout.tsx`, qui seul en avait besoin. Le fil
 * d'Ariane la réclame à son tour : il affiche le nom d'une rubrique
 * — « Administration », « Parcours » — sans savoir où elle mène, si bien
 * que le maillon ne menait nulle part. Mesuré au navigateur, il portait
 * exactement la couleur du seul vrai lien du fil en thème clair, et une
 * couleur **plus claire** que lui en thème sombre : rien ne disait qu'il
 * était inerte, et on cliquait dessus.
 *
 * Les deux la lisent donc ici. Aucune entrée n'a changé.
 */

import {
    BadgeCheck,
    BookCheck,
    BookOpen,
    Building2,
    CalendarClock,
    CheckCheck,
    CloudUpload,
    Dices,
    FileClock,
    FilePlus2,
    Files,
    GraduationCap,
    HeartHandshake,
    Hourglass,
    LayoutDashboard,
    Library,
    Medal,
    NotebookPen,
    Paperclip,
    PencilLine,
    Route,
    Settings,
    SlidersHorizontal,
    Stamp,
    UserRoundPlus,
    Users,
    type LucideIcon,
} from 'lucide-react'

import type { LibelleRole } from '../types'

export interface EntreeMenu {
    chemin: string
    libelle: string
    icone: LucideIcon
    /** Rôles autorisés ; vide = tout utilisateur connecté. */
    roles: LibelleRole[]
    /**
     * Écrans de détail atteints depuis cette entrée, et qui doivent la
     * laisser allumée. Sans cela, l'agent qui compose une évaluation ne voit
     * plus où il est dans le menu.
     */
    rattachements?: string[]
    /**
     * Écran qui montre les données de l'utilisateur connecté, et seulement
     * les siennes. L'administrateur ne les voit pas : il n'a ni parcours, ni
     * copies, ni carnet, et l'écran s'ouvrirait vide.
     */
    personnel?: boolean
}

export interface Rubrique {
    titre: string
    entrees: EntreeMenu[]
}

export const RUBRIQUES: Rubrique[] = [
    {
        titre: 'Général',
        entrees: [
            { chemin: '/tableau-de-bord', libelle: 'Tableau de bord', icone: LayoutDashboard, roles: [] },
        ],
    },
    {
        // ── Lot 2 : parcours de l'agent ──────────────────────────────────────
        titre: 'Parcours',
        entrees: [
            { chemin: '/parcours/mon-parcours', libelle: 'Mon parcours', icone: Route, roles: ['agent'], personnel: true },
            { chemin: '/parcours/mes-pieces', libelle: 'Mes pièces', icone: Paperclip, roles: ['agent'], personnel: true },
            { chemin: '/parcours/periodes-essai', libelle: "Périodes d'essai", icone: Hourglass, roles: ['chefUnite', 'evaluateur', 'responsable'] },
            { chemin: '/parcours/mentorats', libelle: 'Affecter un mentor', icone: UserRoundPlus, roles: ['chefUnite'] },
            { chemin: '/parcours/mes-mentorats', libelle: 'Mes mentorés', icone: HeartHandshake, roles: ['mentor'], personnel: true },
            { chemin: '/parcours/formations', libelle: 'Formations et stages', icone: GraduationCap, roles: ['instructeur', 'chefUnite', 'evaluateur'] },
            { chemin: '/parcours/resultats-eamac', libelle: 'Résultats EAMAC', icone: BadgeCheck, roles: ['evaluateur'] },
            { chemin: '/parcours/echeances', libelle: 'Échéances de maintien', icone: CalendarClock, roles: ['responsable', 'chefUnite', 'evaluateur'] },
        ],
    },
    {
        // ── Lots 3 et 4 : évaluations ────────────────────────────────────────
        titre: 'Évaluations',
        entrees: [
            { chemin: '/evaluations/questions', libelle: 'Banque de questions', icone: Library, roles: ['evaluateur'] },
            { chemin: '/evaluations/generer', libelle: 'Générer une évaluation', icone: Dices, roles: ['evaluateur'] },
            {
                chemin: '/evaluations/mes-evaluations',
                libelle: 'Mes évaluations',
                icone: PencilLine,
                roles: ['agent'],
                personnel: true,
                // L'écran de composition s'ouvre depuis cette liste.
                rattachements: ['/evaluations/composer'],
            },
            { chemin: '/evaluations/mes-notes', libelle: 'Mes notes', icone: Medal, roles: ['agent'], personnel: true },
            { chemin: '/evaluations/corrections', libelle: 'Corrections', icone: CheckCheck, roles: ['evaluateur', 'chefUnite', 'responsable'] },
        ],
    },
    {
        // ── Lots 5 à 7 : cours, documents, carnet ────────────────────────────
        titre: 'Suivi',
        entrees: [
            { chemin: '/cours', libelle: 'Cours et supports', icone: BookOpen, roles: [] },
            { chemin: '/cours/depot', libelle: 'Déposer un cours', icone: CloudUpload, roles: ['instructeur'] },
            { chemin: '/documents', libelle: 'Mes documents', icone: Files, roles: [] },
            { chemin: '/documents/produire', libelle: 'Produire un document', icone: FilePlus2, roles: ['mentor', 'evaluateur', 'instructeur'] },
            { chemin: '/documents/a-valider', libelle: 'Documents à valider', icone: Stamp, roles: ['chefUnite', 'responsable'] },
            { chemin: '/carnet/mon-carnet', libelle: 'Mon carnet ARCEP', icone: NotebookPen, roles: ['agent'], personnel: true },
            { chemin: '/carnet/a-viser', libelle: 'Carnets à viser', icone: BookCheck, roles: ['chefUnite'] },
        ],
    },
    {
        titre: 'Mon compte',
        entrees: [
            { chemin: '/mes-reglages', libelle: 'Réglages', icone: Settings, roles: [] },
        ],
    },
    {
        titre: 'Administration',
        entrees: [
            { chemin: '/comptes/utilisateurs', libelle: 'Comptes et dossiers', icone: Users, roles: ['administrateur'] },
            { chemin: '/comptes/unites', libelle: 'Unités', icone: Building2, roles: ['administrateur'] },
            { chemin: '/comptes/journal', libelle: 'Journal des connexions', icone: FileClock, roles: ['administrateur'] },
            { chemin: '/comptes/parametres', libelle: 'Paramétrage', icone: SlidersHorizontal, roles: ['administrateur'] },
        ],
    },
]

/**
 * Le premier écran d'une rubrique que cet utilisateur peut ouvrir.
 *
 * C'est la destination du maillon de rubrique dans le fil d'Ariane : depuis
 * « Journal des connexions », cliquer « Administration » ramène aux
 * « Comptes et dossiers ». Rendu vide quand la rubrique est inconnue ou que
 * l'utilisateur n'y voit aucun écran — le fil le laisse alors en texte
 * simple plutôt que de promettre un lien mort.
 *
 * Les écrans personnels (`personnel`) sont écartés : ils n'affichent que les
 * données de leur titulaire, et s'ouvriraient vides pour qui les atteindrait
 * par ce chemin.
 */
export function premierEcranDeRubrique(
    titreRubrique: string,
    peutVoir: (entree: EntreeMenu) => boolean,
): string | undefined {
    const rubrique = RUBRIQUES.find((r) => r.titre === titreRubrique)
    return rubrique?.entrees.find((e) => !e.personnel && peutVoir(e))?.chemin
}
