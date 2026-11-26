"""
Service des fichiers déposés — téléchargement contrôlé.

Les quatre champs fichier du projet (certificat d'un agent, support de cours,
pièce jointe d'un rapport, photo de profil) n'étaient servis que par l'URL
statique de `MEDIA_URL`, ce qui pose deux problèmes :

  - cette URL n'est branchée que si `DEBUG=True` (`config/urls.py`) : en
    production, aucun fichier n'était téléchargeable ;
  - une URL statique ne contrôle rien. Qui connaît le chemin lit le
    certificat de n'importe quel agent, sans jeton ni rôle.

Chaque ressource expose donc son propre point d'entrée `…/download/`, à
l'intérieur du ViewSet qui porte déjà son cloisonnement : `get_object()` filtre
par `get_queryset()`, donc un agent ne télécharge que ce qu'il a le droit de
lire.
"""

from pathlib import Path

from django.http import FileResponse
from rest_framework.exceptions import NotFound


def serve_attachment(field, download_name: str | None = None) -> FileResponse:
    """
    Renvoie le fichier d'un `FileField` en pièce jointe.

    :param field: la valeur du champ (`instance.certificate_file`)
    :param download_name: nom proposé au navigateur ; à défaut, celui du
        fichier stocké. Le nom stocké porte un suffixe aléatoire quand deux
        dépôts se télescopent : un nom lisible vaut mieux pour l'agent qui
        archive la pièce.
    :raises NotFound: champ vide, ou fichier absent du stockage (une ligne
        peut référencer un fichier effacé à la main).
    """
    if not field:
        raise NotFound("Aucun fichier n'est joint à cet élément.")

    try:
        handle = field.open('rb')
    except (FileNotFoundError, ValueError) as exc:
        raise NotFound("Le fichier joint est introuvable dans le stockage.") from exc

    stored_name = Path(field.name).name
    name = download_name or stored_name
    if download_name and Path(stored_name).suffix and not Path(name).suffix:
        # Garder l'extension d'origine : sans elle, le système du poste ne
        # sait pas avec quoi ouvrir la pièce.
        name = f'{name}{Path(stored_name).suffix}'

    return FileResponse(handle, as_attachment=True, filename=name)


def safe_filename(*parts: str) -> str:
    """
    Construit un nom de fichier lisible et sûr à partir de fragments métier.

    `safe_filename('Carnet ARCEP', 'ASE-2024-0104')` → `Carnet-ARCEP_ASE-2024-0104`.
    Les caractères que les systèmes de fichiers refusent sont remplacés, et les
    accents conservés : le nom reste lisible pour l'agent qui archive la pièce.
    """
    #: Caractères refusés par au moins un système de fichiers courant.
    forbidden = set('*?"<>|:;,') | {' ', '/', chr(92), chr(9), chr(10), chr(13)}

    cleaned = []
    for part in parts:
        if not part:
            continue
        text = ''.join('-' if char in forbidden else char
                       for char in str(part).strip())
        text = '-'.join(filter(None, text.split('-')))
        if text:
            cleaned.append(text)
    return '_'.join(cleaned) or 'document'
