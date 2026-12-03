"""
Convention d'identifiant de connexion : « prenom.nom ».

Question 1 de l'audit, tranchée : l'identifiant est distinct du matricule et
prend la forme prénom-point-nom, en minuscules et sans accents.

Le lot 1 avait initialisé l'identifiant avec le matricule, pour qu'aucun compte
ne perde l'accès pendant la restructuration. Cette migration de données les
reconstruit selon la convention retenue.
"""

from django.db import migrations, models


def reconstruire_identifiants(apps, schema_editor):
    """Passe tous les comptes existants à « prenom.nom »."""
    from apps.comptes.utils import normaliser

    Utilisateur = apps.get_model('comptes', 'Utilisateur')

    # On parcourt dans un ordre stable pour que la numérotation des homonymes
    # soit reproductible d'une base à l'autre.
    occupes: set[str] = set()
    for utilisateur in Utilisateur.objects.order_by('pk'):
        base = f'{normaliser(utilisateur.prenom)}.{normaliser(utilisateur.nom)}'.strip('.')
        if not base or base == '.':
            # Prénom et nom vides : on conserve l'identifiant existant.
            occupes.add(utilisateur.identifiant)
            continue

        candidat, compteur = base, 1
        while candidat in occupes:
            compteur += 1
            candidat = f'{base}{compteur}'

        occupes.add(candidat)
        if utilisateur.identifiant != candidat:
            utilisateur.identifiant = candidat
            utilisateur.save(update_fields=['identifiant'])


def restaurer_matricules(apps, schema_editor):
    """Retour en arrière : l'identifiant redevient le matricule."""
    Utilisateur = apps.get_model('comptes', 'Utilisateur')
    for utilisateur in Utilisateur.objects.order_by('pk'):
        if utilisateur.identifiant != utilisateur.matricule:
            utilisateur.identifiant = utilisateur.matricule
            utilisateur.save(update_fields=['identifiant'])


class Migration(migrations.Migration):

    dependencies = [
        ('comptes', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='utilisateur',
            name='identifiant',
            field=models.CharField(
                blank=True,
                help_text=(
                    "Identifiant saisi sur la page de connexion (DS01). "
                    "Construit automatiquement sous la forme « prenom.nom » "
                    "s'il est laissé vide."
                ),
                max_length=50,
                unique=True,
                verbose_name='Identifiant de connexion',
            ),
        ),
        migrations.RunPython(reconstruire_identifiants, restaurer_matricules),
    ]
