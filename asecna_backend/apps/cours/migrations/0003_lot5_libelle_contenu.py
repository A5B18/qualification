"""Lot 5 — libellé du champ « contenu » (hors conception, conservé)."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('cours', '0002_lot5_cours_autonome'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cours',
            name='contenu',
            field=models.TextField(blank=True, verbose_name='Contenu'),
        ),
    ]
