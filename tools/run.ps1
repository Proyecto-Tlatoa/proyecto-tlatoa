<#
.SYNOPSIS
    Runner centralizado de desarrollo para Proyecto Tlatoa (PowerShell / Windows).
.DESCRIPTION
    Punto de entrada unificado para chequeos de salud, pruebas, compilación de catálogo y linting.
#>
param (
    [Parameter(Position = 0, Mandatory = $false)]
    [string]$Action = "help",

    [Parameter(Position = 1, Mandatory = $false)]
    [string]$Target = "",

    [Parameter(Position = 2, Mandatory = $false, ValueFromRemainingArguments = $true)]
    [string[]]$Extra = @()
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $scriptDir

switch ($Action) {
    "health" {
        Write-Host "Verificando salud de Proyecto Tlatoa..." -ForegroundColor Cyan
        $pyFiles = Get-ChildItem -Path "$rootDir\app" -Filter "*.py" -Recurse | ForEach-Object { $_.FullName }
        python -m py_compile $pyFiles
        python "$rootDir\tools\audit_encoding.py"
        python -m unittest discover -s "$rootDir\tests" -v
        Write-Host "Entorno saludable y verificado." -ForegroundColor Green
        exit $LASTEXITCODE
    }
    "lint" {
        Write-Host "Validando sintaxis Python..." -ForegroundColor Cyan
        if ($Target) {
            python -m py_compile $Target
        } else {
            $pyFiles = Get-ChildItem -Path "$rootDir\app" -Filter "*.py" -Recurse | ForEach-Object { $_.FullName }
            python -m py_compile $pyFiles
        }
        exit $LASTEXITCODE
    }
    "build:pages" {
        python "$rootDir\tools\build_mobile_db.py"
        python "$rootDir\tools\build_pages_site.py"
        exit $LASTEXITCODE
    }
    "git:status" {
        git status
        exit $LASTEXITCODE
    }
    "python" {
        python $Target $Extra
        exit $LASTEXITCODE
    }
    "py" {
        python $Target $Extra
        exit $LASTEXITCODE
    }
    default {
        Write-Host "Comandos disponibles:" -ForegroundColor Yellow
        Write-Host "  health       - Compila app/*.py, audita codificación y corre tests"
        Write-Host "  lint         - Valida sintaxis Python"
        Write-Host "  build:pages  - Compila SQLite unificado y PWA estática"
        Write-Host "  git:status   - Muestra el estado del repositorio Git"
        Write-Host "  python [...] - Ejecuta script de Python"
    }
}
