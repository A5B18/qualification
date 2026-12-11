"""Administration Django de l'application « comptes »."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import (
    AttributionRole,
    JournalAction,
    JournalConnexion,
    Parametre,
    Role,
    Unite,
    Utilisateur,
)


class AttributionRoleInline(admin.TabularInline):
    model = AttributionRole
    fk_name = 'utilisateur'
    extra = 0
    autocomplete_fields = ['role']
    readonly_fields = ['dateAttribution', 'dateRevocation']


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    """Fiche utilisateur : identité, unité (RG13) et rôles cumulables (RG22)."""

    list_display = ['matricule', 'identifiant', 'nomComplet', 'unite', 'actif']
    list_filter = ['actif', 'unite', 'attributions__role__libelle']
    search_fields = ['matricule', 'identifiant', 'nom', 'prenom', 'email']
    ordering = ['matricule']
    inlines = [AttributionRoleInline]

    fieldsets = (
        (None, {'fields': ('identifiant', 'password')}),
        (_('Identité'), {
            'fields': ('matricule', 'nom', 'prenom', 'email', 'telephone', 'photo'),
        }),
        (_('Parcours'), {'fields': ('dateRecrutement', 'unite')}),
        (_('État'), {'fields': ('actif', 'is_staff', 'is_superuser')}),
        (_('Permissions Django'), {
            'classes': ('collapse',),
            'fields': ('groups', 'user_permissions'),
        }),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'identifiant', 'matricule', 'nom', 'prenom', 'email',
                'unite', 'password1', 'password2',
            ),
        }),
    )


@admin.register(Unite)
class UniteAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'localisation', 'active']
    search_fields = ['code', 'libelle']
    list_filter = ['active']


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['libelle']
    search_fields = ['libelle']


@admin.register(JournalConnexion)
class JournalConnexionAdmin(admin.ModelAdmin):
    """RG12 — consultation seule : le journal ne se modifie pas."""

    list_display = ['dateHeure', 'identifiantSaisi', 'utilisateur', 'resultat', 'adresseIP']
    list_filter = ['resultat', 'dateHeure']
    search_fields = ['identifiantSaisi', 'utilisateur__matricule']
    date_hierarchy = 'dateHeure'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(JournalAction)
class JournalActionAdmin(admin.ModelAdmin):
    list_display = ['dateHeure', 'utilisateur', 'methode', 'chemin', 'codeReponse']
    list_filter = ['methode', 'dateHeure']
    search_fields = ['chemin', 'utilisateur__matricule']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Parametre)
class AdminParametre(admin.ModelAdmin):
    """
    Secours technique. Le réglage ordinaire passe par l'écran de paramétrage,
    qui contrôle les bornes ; ici, rien ne les vérifie.
    """

    list_display = ['cle', 'valeur', 'modifiePar', 'dateModification']
    search_fields = ['cle']
    readonly_fields = ['dateModification']
