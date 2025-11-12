# ============================================================================
# download_videos.ps1 - Script para baixar videos de exemplo para VAR DSS
# ============================================================================
# VERSAO: 1.1 - Links atualizados pelo usuário

Write-Host "============================================================"
Write-Host "Download de Videos de Exemplo (VAR DSS)" -ForegroundColor Cyan
Write-Host "============================================================"
Write-Host "Este script vai baixar videos do YouTube para:"
Write-Host "  - data/labeled/normal"
Write-Host "  - data/labeled/falta"
Write-Host "  - data/labeled/penalti"
Write-Host ""

# --- 1. Confirmacao do Usuario ---
$confirm = Read-Host "Deseja continuar? (s/n)"
if ($confirm -ne 's') {
    Write-Host "Download cancelado." -ForegroundColor Yellow
    exit
}

# --- 2. Verificacao de Dependencia (yt-dlp) ---
Write-Host "`nVerificando dependencias..." -ForegroundColor Green
$ytDlp = Get-Command yt-dlp -ErrorAction SilentlyContinue

if (-not $ytDlp) {
    Write-Host "yt-dlp nao encontrado. Instalando..." -ForegroundColor Yellow
    try {
        pip install yt-dlp
        Write-Host "[OK] yt-dlp instalado com sucesso." -ForegroundColor Green
    }
    catch {
        Write-Host "[ERRO] Falha ao instalar yt-dlp." -ForegroundColor Red
        Write-Host "Rode: pip install yt-dlp" -ForegroundColor Yellow
        exit 1
    }
}
else {
    Write-Host "[OK] yt-dlp ja esta instalado." -ForegroundColor Green
}

# --- 3. Lista de Videos para Baixar ---
# Links fornecidos pelo usuário
$videos = @(
    @{ Categoria = "penalti"; URL = "https://www.youtube.com/watch?v=CxLTsu7-qno" },
    @{ Categoria = "penalti"; URL = "https://www.youtube.com/shorts/LlDv15bhKm0" },
    @{ Categoria = "falta";   URL = "https://www.youtube.com/shorts/X6RbU0mZt-g" },
    @{ Categoria = "normal";  URL = "https://www.youtube.com/shorts/47jgLM0-0h0" }
)

# --- 4. Processo de Download ---
Write-Host "`nIniciando downloads..." -ForegroundColor Green
$successCount = 0
$failCount = 0
$videoCounters = @{ "falta" = 0; "penalti" = 0; "normal" = 0 }

$ytDlpArgs = "-f", "18", "--no-playlist", "--no-overwrites"

foreach ($video in $videos) {
    $categoria = $video.Categoria
    $url = $video.URL
    
    $videoCounters[$categoria]++
    $videoIndex = $videoCounters[$categoria]
    
    $outPath = "data\labeled\$categoria\"
    $outTemplate = "$($categoria)_$($videoIndex)_%(id)s.%(ext)s"
    $fullOutTemplate = Join-Path $outPath $outTemplate
    
    Write-Host "`nBaixando: $categoria [$videoIndex]" -ForegroundColor White
    Write-Host "URL: $url"

    try {
        & yt-dlp $ytDlpArgs "-o" $fullOutTemplate $url
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[OK] Salvo em $outPath" -ForegroundColor Green
            $successCount++
        }
        else {
            Write-Host "[ERRO] Falha (codigo: $LASTEXITCODE)" -ForegroundColor Red
            $failCount++
        }
    }
    catch {
        Write-Host "[ERRO] Excecao: $_" -ForegroundColor Red
        $failCount++
    }
}

# --- 5. Relatorio Final ---
Write-Host "`n============================================================"
Write-Host "RELATORIO FINAL" -ForegroundColor Cyan
Write-Host "============================================================"
Write-Host "Total tentados: $($successCount + $failCount)" -ForegroundColor White
Write-Host "[OK] Sucesso: $successCount" -ForegroundColor Green
Write-Host "[ERRO] Falhados: $failCount" -ForegroundColor Red
Write-Host "`nDownloads concluidos."