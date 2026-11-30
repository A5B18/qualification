"""
OBSOLÈTE — conservé pour compatibilité.

Le contrôle d'accès par rôle (ENF2) est désormais implémenté par
`apps.comptes.permissions.role_requis()`, conformément à la section 3 du
dossier de développement. Ce module réexporte les nouveaux noms afin qu'aucun
import existant ne se casse ; il sera supprimé sur votre accord.
"""

from apps.comptes.permissions import (  # noqa: F401
    AdministrateurRequis,
    ApprobateurRequis,
    ChefUniteRequis,
    EstAuthentifieEtActif,
    EstProprietaireOuHabilite,
    EvaluateurOuApprobateurRequis,
    EvaluateurOuChefUniteRequis,
    EvaluateurOuInstructeurRequis,
    EvaluateurRequis,
    InstructeurRequis,
    LectureSeule,
    MentorRequis,
    role_requis,
)
