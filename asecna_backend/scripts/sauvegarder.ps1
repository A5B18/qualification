<#
    ENF8 — Sauvegarde quotidienne de la base de données.

    Produit un fichier SQL horodaté dans `sauvegardes/`, puis supprime les
    sauvegardes plus anciennes que la rétention demandée.

    Utilisation manuelle :
        powershell -ExecutionPolicy Bypass -File scripts\sauvegarder.ps1

    Recopie hors de la machine (fortement conseillée : une sauvegarde qui ne
    quitte pas le serveur ne protège pas d'une panne de disque) :
        ... -File scripts\sauvegarder.ps1 -CopieVers \\serveur\sauvegardes

    Planification (ENF8 — « sauvegarde planifiée ») : à exécuter une fois,
    dans une invite de commande administrateur, pour une sauvegarde chaque
    nuit à 1 h du matin :

        schtasks /Create /SC DAILY /ST 01:00 /TN "QIP - sauvegarde base" ^
          /TR "powershell -ExecutionPolicy Bypass -File C:\chemin\vers\asecna_backend\scripts\sauvegarder.ps1"

    Sous Linux, l'équivalent est une ligne de crontab :
        0 1 * * * /chemin/vers/asecna_backend/scripts/sauvegarder.sh

    Le mot de passe n'est jamais écrit dans ce script : il est lu dans `.env`
    (exigence du dossier — « les paramètres sensibles vont dans .env »).
#>

param(
    # Nombre de jours de sauvegardes à conserver.
    [int]$Retention = 30,

    # Dossier de recopie hors de la machine : partage réseau, disque externe.
    # Sans lui, la sauvegarde reste sur le serveur qui porte la base — une
    # panne de disque emporte alors les deux. Le paramètre s'appelle CopieVers
    # et non Destination : PowerShell ne distingue pas la casse des variables,
    # et $destination désigne déjà le fichier produit.
    [string]$CopieVers = '',

    # Chemin de pg_dump, s'il n'est pas dans le PATH. Par défaut, le script
    # le cherche dans le PATH puis dans les installations PostgreSQL
    # habituelles sous Windows.
    [string]$PgDump = ''
)

$ErrorActionPreference = 'Stop'

$racine = Split-Path -Parent $PSScriptRoot
$fichierEnv = Join-Path $racine '.env'
$dossierSauvegardes = Join-Path $racine 'sauvegardes'

if (-not (Test-Path $fichierEnv)) {
    Write-Error "Fichier .env introuvable : $fichierEnv"
}
if (-not (Test-Path $dossierSauvegardes)) {
    New-Item -ItemType Directory -Path $dossierSauvegardes | Out-Null
}

# ── Localisation de pg_dump ─────────────────────────────────────────────────

function Resolve-PgDump([string]$chemin) {
    if ($chemin) {
        if (Test-Path $chemin) { return $chemin }
        Write-Error "pg_dump introuvable au chemin indiqué : $chemin"
    }

    $surPath = Get-Command 'pg_dump' -ErrorAction SilentlyContinue
    if ($surPath) { return $surPath.Source }

    # Installations Windows habituelles, version la plus récente d'abord.
    $base = Join-Path ${env:ProgramFiles} 'PostgreSQL'
    if (Test-Path $base) {
        $candidats = Get-ChildItem -Path $base -Directory -ErrorAction SilentlyContinue |
                     Sort-Object Name -Descending |
                     ForEach-Object { Join-Path $_.FullName (Join-Path 'bin' 'pg_dump.exe') } |
                     Where-Object { Test-Path $_ }
        if ($candidats) { return @($candidats)[0] }
    }

    $exemple = Join-Path ${env:ProgramFiles} (Join-Path 'PostgreSQL' (Join-Path '18' (Join-Path 'bin' 'pg_dump.exe')))
    Write-Error ("pg_dump est introuvable. Ajoutez le dossier bin de PostgreSQL au " +
                 "PATH, ou relancez le script avec -PgDump '$exemple'.")
}

$cheminPgDump = Resolve-PgDump $PgDump

# ── Lecture des paramètres de connexion dans .env ───────────────────────────

$parametres = @{}
foreach ($ligne in Get-Content $fichierEnv -Encoding UTF8) {
    $ligne = $ligne.Trim()
    if ($ligne -and -not $ligne.StartsWith('#') -and $ligne.Contains('=')) {
        $morceaux = $ligne.Split('=', 2)
        $parametres[$morceaux[0].Trim()] = $morceaux[1].Trim()
    }
}

$base = $parametres['DB_NAME']
$utilisateur = $parametres['DB_USER']
$hote = if ($parametres['DB_HOST']) { $parametres['DB_HOST'] } else { 'localhost' }
$port = if ($parametres['DB_PORT']) { $parametres['DB_PORT'] } else { '5432' }

if (-not $base) { Write-Error "DB_NAME absent de .env." }

$horodatage = Get-Date -Format 'yyyyMMdd_HHmmss'
$destination = Join-Path $dossierSauvegardes ($base + '_' + $horodatage + '.sql')

# pg_dump lit le mot de passe dans PGPASSWORD : il ne figure donc pas sur la
# ligne de commande, et n'apparaît pas dans la liste des processus.
$env:PGPASSWORD = $parametres['DB_PASSWORD']
try {
    & $cheminPgDump --host=$hote --port=$port --username=$utilisateur `
                    --dbname=$base --format=plain --file=$destination
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pg_dump a échoué (code $LASTEXITCODE)."
    }
}
finally {
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
}

$taille = [math]::Round((Get-Item $destination).Length / 1MB, 2)
Write-Output "Sauvegarde écrite : $destination ($taille Mo)"

# ── Recopie hors machine ───────────────────────────────────────────

if ($CopieVers) {
    if (-not (Test-Path $CopieVers)) {
        Write-Error "Dossier de recopie introuvable : $CopieVers"
    }
    $copie = Join-Path $CopieVers (Split-Path -Leaf $destination)
    Copy-Item -Path $destination -Destination $copie -Force
    Write-Output "Copie hors machine : $copie"
}

# ── Rétention ───────────────────────────────────────────────────────────────

$limite = (Get-Date).AddDays(-$Retention)
$anciennes = Get-ChildItem -Path $dossierSauvegardes -Filter ($base + '_*.sql') |
             Where-Object { $_.LastWriteTime -lt $limite }
foreach ($fichier in $anciennes) {
    Remove-Item $fichier.FullName -Confirm:$false
    Write-Output "Sauvegarde supprimée (plus de $Retention jours) : $($fichier.Name)"
}
