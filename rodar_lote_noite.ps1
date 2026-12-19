<#
.SYNOPSIS
    Rotina Noturna 100% Automática — Open YouTube Factory (PT-BR e/ou EN-US)
.DESCRIPTION
    1. Produz os episódios passados por parâmetro em PT-BR (gera FLUX grátis via Cloudflare)
       e depois em EN-US (reaproveita 100% das imagens do cache visual — 0 custo, 2x mais rápido).
    2. Limpa pastas temporárias (_work) dos episódios concluídos para manter o disco D: leve.
    3. Executa src.batch_uploader para subir e agendar tudo automaticamente via YouTube Data API v3.
.EXAMPLE
    .\rodar_lote_noite.ps1 6 7
    .\rodar_lote_noite.ps1 8 9 -SemUpload
#>

param(
    [Parameter(Mandatory = $true, Position = 0, ValueFromRemainingArguments = $true)]
    [int[]]$Episodios,

    [switch]$SemUpload,
    [switch]$ManterWork
)

Set-Location $PSScriptRoot

# Desativa QuickEdit Mode do Console Windows (clicar na janela nunca mais congela a produção!)
Add-Type -Namespace Win32 -Name ConsoleHelper -MemberDefinition @"
[DllImport("kernel32.dll", SetLastError=true)] public static extern IntPtr GetStdHandle(int nStdHandle);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool SetConsoleMode(IntPtr hConsoleHandle, uint dwMode);
"@ -ErrorAction SilentlyContinue
try {
    $h = [Win32.ConsoleHelper]::GetStdHandle(-10)
    $mode = [uint32]0
    if ([Win32.ConsoleHelper]::GetConsoleMode($h, [ref]$mode)) {
        $newMode = ($mode -band (-bnot [uint32]0x0040)) -bor [uint32]0x0080
        [void][Win32.ConsoleHelper]::SetConsoleMode($h, $newMode)
    }
} catch {}

$py = ".\.venv\Scripts\python.exe"

Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host " ROTINA NOTURNA v7.0 — Episódios: $($Episodios -join ', ')" -ForegroundColor Yellow
Write-Host " Início: $(Get-Date -Format 'dd/MM/yyyy HH:mm:ss')" -ForegroundColor Gray
Write-Host "================================================================`n" -ForegroundColor Cyan

foreach ($ep in $Episodios) {
    foreach ($lang in @("pt-BR", "en-US")) {
        Write-Host "`n----------------------------------------------------------------" -ForegroundColor DarkCyan
        Write-Host " [$(Get-Date -Format 'HH:mm:ss')] PRODUZINDO EPISÓDIO #$ep [$lang]" -ForegroundColor Yellow
        Write-Host "----------------------------------------------------------------" -ForegroundColor DarkCyan

        & $py -u run_pipeline.py --editorial-id $ep --langs $lang
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[AVISO] Episódio #$ep [$lang] retornou código $LASTEXITCODE. Seguindo para o próximo..." -ForegroundColor Red
        }
    }
}

if (-not $SemUpload) {
    Write-Host "`n================================================================" -ForegroundColor Green
    Write-Host " [$(Get-Date -Format 'HH:mm:ss')] AGENDANDO NOVOS VÍDEOS NO YOUTUBE (PT + EN)" -ForegroundColor Green
    Write-Host "================================================================" -ForegroundColor Green
    & $py -u -m src.batch_uploader --langs pt-BR en-US
}

if (-not $ManterWork) {
    Write-Host "`n[LIMPEZA] Removendo pastas temporárias _work de episódios já concluídos..." -ForegroundColor DarkGray
    $removed = 0
    Get-ChildItem (Join-Path $PSScriptRoot "output") -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $epDir = $_
        foreach ($lang in @("pt-BR", "en-US")) {
            $workDir = Join-Path $epDir.FullName "$lang\_work"
            $metaFile = Join-Path $epDir.FullName "$lang\metadata.json"
            if ((Test-Path $workDir) -and (Test-Path $metaFile)) {
                Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
                $removed++
            }
        }
    }
    Write-Host "[LIMPEZA] $removed pastas _work removidas com segurança." -ForegroundColor DarkGray
}

Write-Host "`n================================================================" -ForegroundColor Green
Write-Host " ROTINA NOTURNA FINALIZADA! $(Get-Date -Format 'dd/MM/yyyy HH:mm:ss')" -ForegroundColor Green
Write-Host "================================================================`n" -ForegroundColor Green
