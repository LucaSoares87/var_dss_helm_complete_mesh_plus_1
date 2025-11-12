# ============================================================================
# run_api.ps1 - Executar API com verificações automáticas
# Executar: .\run_api.ps1
# ============================================================================

Write-Host "🚀 INICIANDO API VAR DSS" -ForegroundColor Cyan
Write-Host "================================`n" -ForegroundColor Cyan

# Verificar diretório
$expected_path = "app/main.py"
if (!(Test-Path $expected_path)) {
    Write-Host "❌ Erro: app/main.py não encontrado" -ForegroundColor Red
    Write-Host "   Localização atual: $(pwd)" -ForegroundColor Yellow
    Write-Host "   Tente: cd (raiz do projeto)" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ app/main.py encontrado" -ForegroundColor Green

# Verificar venv
if (!(Test-Path ".\.venv\Scripts\Activate.ps1")) {
    Write-Host "❌ Virtual environment não encontrado" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Virtual environment encontrado" -ForegroundColor Green

# Ativar venv
Write-Host "`n🔧 Ativando virtual environment..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Verificar FastAPI
Write-Host "`n📦 Verificando dependências..." -ForegroundColor Yellow

python -c "import fastapi; print('✅ FastAPI OK')" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️ FastAPI não instalado, instalando..." -ForegroundColor Yellow
    pip install fastapi uvicorn > $null 2>&1
}

python -c "import uvicorn; print('✅ Uvicorn OK')" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️ Uvicorn não instalado, instalando..." -ForegroundColor Yellow
    pip install uvicorn > $null 2>&1
}

# Iniciar API
Write-Host "`n🚀 Iniciando API..." -ForegroundColor Green
Write-Host "   URL: http://localhost:8000" -ForegroundColor Cyan
Write-Host "   Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "   Health: http://localhost:8000/health" -ForegroundColor Cyan
Write-Host "`n   Pressione CTRL+C para parar`n" -ForegroundColor Yellow

python app/main.py