#!/bin/bash

# ============================================================================
# setup_project.sh - Inicializa estrutura completa do VAR DSS
# ============================================================================
# Uso: bash setup_project.sh

set -e

echo "🚀 Iniciando setup do projeto VAR DSS..."

PROJECT_ROOT="."
VERSION="1.0.0"

# === CRIAR ESTRUTURA DE DIRETÓRIOS ===
echo "📁 Criando estrutura de diretórios..."

mkdir -p {app,config,models,tests,tests/unit,tests/integration,tests/e2e}
mkdir -p {mlops,mlops/configs,mlops/models}
mkdir -p {charts/var-dss,charts/var-dss/templates}
mkdir -p {.github/workflows}
mkdir -p {docs}
mkdir -p {scripts,scripts/k8s,scripts/docker}
mkdir -p {data,data/labeled,data/raw}

echo "✅ Diretórios criados!"

# === CRIAR ARQUIVOS ===
echo "📝 Criando arquivos de configuração..."

# .gitignore
cat > .gitignore << 'EOF'
__pycache__/
*.py[cod]
.Python
venv/
build/
dist/
*.egg-info/
.vscode/
.idea/
.coverage
.pytest_cache/
htmlcov/
*.pt
*.pkl
*.h5
.env
secrets/
EOF

# Makefile
cat > Makefile << 'EOF'
.PHONY: help install test lint format clean docker-build docker-push

help:
	@echo "VAR DSS - Available commands:"
	@echo "  make install      - Install dependencies"
	@echo "  make test         - Run tests"
	@echo "  make clean        - Clean up"

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache .coverage
EOF

echo "✅ Arquivos criados!"

# === CRIAR APP SAMPLE ===
cat > app/__init__.py << 'EOF'
"""VAR DSS - Video Assistant Referee Decision Support System"""
__version__ = "1.0.0"
EOF

cat > app/main.py << 'EOF'
"""FastAPI main application"""
from fastapi import FastAPI

app = FastAPI(
    title="VAR DSS API",
    version="1.0.0"
)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0"
    }

@app.get("/ready")
async def readiness_check():
    return {"ready": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
EOF

echo "✅ Estrutura de aplicação criada!"

echo ""
echo "════════════════════════════════════════════════════════"
echo "✅ PROJETO VAR DSS INICIALIZADO COM SUCESSO!"
echo "════════════════════════════════════════════════════════"
echo ""
echo "🚀 Próximos passos:"
echo "  1. make install          # Instalar dependências"
echo "  2. python app/main.py    # Testar aplicação"
echo "  3. docker build -t var-dss-api:1.0.0 ."
echo ""