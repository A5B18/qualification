"""
Tournures françaises partagées par les écrans et les pièces.

`de_` vivait dans `core.pdf`, avec les canevas. Les libellés des modèles en
ont besoin eux aussi — « Essai de Aminata SANKARA » se lit mal partout, pas
seulement sur un PDF — et un `__str__` de modèle n'a pas à faire entrer
ReportLab pour élider une préposition. La fonction est donc ici, et
`core.pdf` la réexporte : rien de ce qui l'importait ne change.
"""

#: Voyelles devant lesquelles « de » s'élide, accents compris.
VOYELLES = 'aàâeéèêëiîïoôuùûüAÀÂEÉÈÊËIÎÏOÔUÙÛÜ'


def de_(texte: str) -> str:
    """
    « de » élidé devant une voyelle : de_('Oumar CAMARA') → « d'Oumar CAMARA ».

    Les objets des documents sont composés à partir du nom de l'agent :
    « Carnet ARCEP de Amadou DIALLO » se lisait mal sur une pièce officielle.
    """
    return f"d'{texte}" if texte[:1] in VOYELLES else f'de {texte}'


__all__ = ['VOYELLES', 'de_']
