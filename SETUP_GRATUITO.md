# 🆓 SETUP COMPLETO COM FERRAMENTAS GRATUITAS

## Pré-requisitos

### Obrigatório
- Windows 10+ ou Mac/Linux
- Python 3.11+
- 8GB RAM mínimo
- 50GB disco livre
- Conexão internet (para downloads)

### Opcional (mas recomendado)
- GPU (NVIDIA com CUDA) - para treinamento mais rápido
- Docker Desktop - para ambiente isolado

---

## PASSO 1: Instalar Python

### Windows
```powershell
# Baixar do https://python.org (versão 3.13)
# Ou usar Scoop/Chocolatey

scoop install python
# Ou
choco install python
```

### macOS
```bash
brew install python@3.13
```

### Linux (Ubuntu)
```bash
sudo apt update
sudo apt install python3.13 python3.13-venv python3-pip
```

---

## PASSO 2: Clonar Projeto
```bash
# Navegar para local desejado
cd C:\Projects  # Windows
# ou
cd ~/Projects   # Mac/Linux

# Clonar repositório
git clone https://github.com/LucaSoares87/var_dss_helm_complete_mesh_plus.git
cd var_dss_helm_complete_mesh_plus

# Ou criar nova pasta
mkdir var_dss_local
cd var_dss_local

# Inicializar git e copiar arquivos
git init
```

---

## PASSO 3: Criar Virtual Environment
```powershell
# Windows
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Mac/Linux
python3.13 -m venv .venv
source .venv/bin/activate
```

---

## PASSO 4: Instalar Dependências
```bash
# Upgrade pip
pip install --upgrade pip

# Instalar requirements
pip install -r requirements.txt

# Verificar
pip list | head -20
```

### Se alguma falhar:
```bash
# OpenCV pode precisar de sistema
pip install opencv-python-headless  # sem interface gráfica

# PyTorch (versão CPU é mais leve)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Se tiver GPU NVIDIA
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

---

## PASSO 5: Instalar PostgreSQL (Gratuito)

### Windows
```powershell
# Via Scoop
scoop install postgresql

# Ou via https://www.postgresql.org/download/windows/

# Iniciar serviço
pg_ctl -D "C:\Program Files\PostgreSQL\16\data" start

# Ou via Windows Services (postgresql-x64-16)
```

### macOS
```bash
brew install postgresql

# Iniciar
brew services start postgresql
```

### Linux
```bash
sudo apt install postgresql postgresql-contrib

# Iniciar
sudo systemctl start postgresql
```

---

## PASSO 6: Criar Banco de Dados
```bash
# Conectar ao PostgreSQL
psql -U postgres

# No prompt psql:
CREATE USER var_user WITH PASSWORD 'var_password';
CREATE DATABASE var_dss_db OWNER var_user;
ALTER ROLE var_user CREATEDB;

# Sair
\q

# Aplicar schema
psql -U var_user -d var_dss_db -f database_schema.sql
```

---

## PASSO 7: Instalar Redis (Gratuito)

### Windows
```powershell
# Via Scoop
scoop install redis

# Iniciar
redis-server
```

### macOS
```bash
brew install redis

# Iniciar
brew services start redis
```

### Linux
```bash
sudo apt install redis-server

# Iniciar
sudo systemctl start redis-server
```

---

## PASSO 8: Configurar Variáveis de Ambiente
```bash
# Copiar template
cp .env.example .env

# Editar .env com seus valores
```

**.env**
```bash
DATABASE_URL=postgresql://var_user:var_password@localhost:5432/var_dss_db
REDIS_URL=redis://localhost:6379
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## PASSO 9: Download de YOLO
```bash
# Baixar modelo YOLO (primeira vez apenas)
python scripts/download_model_yolo.py

# Isto vai baixar ~150MB
# Salvo em: ~/.cache/ultralytics/
```

---

## PASSO 10: Preparar Dataset
```bash
# Criar estrutura
python scripts/prepare_dataset.py

# Adicionar vídeos manualmente em:
# data/labeled/normal/
# data/labeled/falta/
# data/labeled/penalti/

# Validar
python scripts/prepare_dataset.py
```

---

## PASSO 11: Executar Testes
```bash
# Testes unitários
pytest tests/ -v

# Teste da API
python -m pytest tests/test_api.py -v
```

---

## PASSO 12: Iniciar Aplicação

### Opção A: Executar diretamente
```bash
python app/main.py

# Acessar em: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Opção B: Usar Docker (mais fácil)
```bash
# Instalar Docker Desktop
# https://www.docker.com/products/docker-desktop

# Na raiz do projeto
docker-compose up -d

# Verificar
docker ps

# Logs
docker-compose logs -f api

# Parar
docker-compose down
```

---

## Verificação Final
```bash
# Testar API
curl http://localhost:8000/health

# Esperado: {"status": "healthy", "version": "1.0.0"}

# Acessar Docs
# http://localhost:8000/docs

# Acessar PgAdmin (se usando Docker)
# http://localhost:5050
# admin@var-dss.local / admin
```

---

## Troubleshooting

### Erro: "Python não encontrado"
```bash
# Adicionar Python ao PATH
# Windows: Ir em Configurações > Variáveis de Ambiente
# Adicionar: C:\Users\username\AppData\Local\Programs\Python\Python313

# Reiniciar terminal
```

### Erro: "ModuleNotFoundError: No module named 'cv2'"
```bash
pip install --upgrade opencv-python
```

### Erro: "PostgreSQL connection refused"
```bash
# Verificar se está rodando
psql -U postgres -c "SELECT 1"

# Windows: abrir pgAdmin (painel de controle)
# macOS: brew services list
# Linux: sudo systemctl status postgresql
```

### Erro: "YOLO model not downloading"
```bash
# Manualmente
from ultralytics import YOLO
YOLO("yolov8n.pt")  # Vai baixar

# Ou via curl
curl -L "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt" -o ~/.cache/ultralytics/yolov8n.pt
```

### App rodando lentamente
```bash
# Se tiver GPU
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Se apenas CPU, considere:
# - Reduzir resolução de vídeo
# - Aumentar sample_rate (processar menos frames)
# - Usar YOLO nano ao invés de small
```

---

## Recursos Locais

| Serviço | URL | Credenciais |
|---------|-----|-------------|
| API | http://localhost:8000 | - |
| Docs OpenAPI | http://localhost:8000/docs | - |
| PgAdmin | http://localhost:5050 | admin@var-dss.local / admin |
| Jupyter (se Docker) | http://localhost:8888 | - |
| Redis | localhost:6379 | - |
| PostgreSQL | localhost:5432 | var_user / var_password |

---

## Próximas Etapas

1. ✅ Setup concluído
2. Preparar dataset (100+ vídeos)
3. Treinar modelo: `python scripts/train_model.py`
4. Testar API: `curl -X POST http://localhost:8000/predict ...`
5. Criar frontend: `streamlit run frontend/app.py`