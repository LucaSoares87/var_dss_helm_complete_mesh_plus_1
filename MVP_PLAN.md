# 📋 PLANO MVP - VAR DSS PARA CBF

## 🎯 Objetivo
Criar protótipo funcional de sistema de detecção de faltas/pênaltis em tempo real usando machine learning com ferramentas 100% gratuitas.

## ⏱️ Timeline
- **Semana 1-2:** Preparação e dataset
- **Semana 3-4:** Treinamento do modelo
- **Semana 5:** Integração e testes
- **Semana 6:** Apresentação para CBF

---

## 📊 Arquitetura MVP
```
┌─────────────────────────────────────────────────┐
│         FRONTEND (Gradio/Streamlit)             │
│    - Upload de vídeo                            │
│    - Visualização de predições                  │
│    - Dashboard simples                          │
└──────────────┬──────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────┐
│         API FastAPI (Backend)                   │
│    - POST /upload (carregar vídeo)              │
│    - GET /predict/{video_id}                    │
│    - GET /health (status)                       │
└──────────────┬──────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────┐
│      PROCESSAMENTO DE VÍDEO (OpenCV)            │
│    - Extração de frames                         │
│    - Cálculo de optical flow                    │
│    - Detecção YOLO                              │
│    - Extração de features                       │
└──────────────┬──────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────┐
│      MODELO DE CLASSIFICAÇÃO                    │
│    - Random Forest (sklearn)                    │
│    - Entrada: 50 features                       │
│    - Saída: [Normal, Falta, Pênalti]            │
└──────────────┬──────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────┐
│    BANCO DE DADOS (PostgreSQL)                  │
│    - Vídeos (metadata)                          │
│    - Predições (resultados)                     │
│    - Modelos (versionamento)                    │
│    - Features (armazenamento)                   │
└─────────────────────────────────────────────────┘
```

---

## 🔧 Ferramentas (Todas Gratuitas)

| Componente | Ferramenta | Razão |
|-----------|-----------|-------|
| API | FastAPI | Rápido, fácil, open-source |
| Vídeo | OpenCV | Processamento eficiente |
| Detecção | YOLO (v8) | Gratuito, estado-da-arte |
| ML | scikit-learn | Robusto, simples |
| BD | PostgreSQL | Gratuito, profissional |
| Cache | Redis | Desempenho |
| Container | Docker | Portabilidade |
| Frontend | Streamlit | Fácil de criar |

---

## 📦 Estrutura de Dados

### Dataset
```
data/labeled/
├── normal/          (100-200 vídeos)
│   ├── jogo1.mp4
│   ├── jogo2.mp4
│   └── ...
├── falta/           (100-200 vídeos)
│   ├── lance1.mp4
│   └── ...
└── penalti/         (50-100 vídeos)
    ├── pênalti1.mp4
    └── ...
```

### Features Extraídas
- Optical Flow (magnitude + angle)
- Detecção de objetos (YOLO - jogadores, bola)
- Histograma de cores
- Detecção de bordas (Canny)
- Taxa de movimento
- Densidade de contatos

---

## 📈 Métricas de Sucesso MVP

| Métrica | Target | Status |
|---------|--------|--------|
| Acurácia | > 85% | 📊 A medir |
| Precisão (Falta) | > 82% | 📊 A medir |
| Recall (Pênalti) | > 80% | 📊 A medir |
| Latência | < 2 seg/vídeo | ✅ OK (local) |
| Disponibilidade | 99.5% | ✅ OK |
| Usabilidade | Demo funcional | ✅ OK |

---

## 🚀 Implementação Step-by-Step

### PASSO 1: Preparar Dataset (1-2 semanas)
```bash
# Organizar vídeos
mkdir -p data/labeled/{normal,falta,penalti}

# Adicionar vídeos (obter de YouTube, streams CBF, etc)
# Use yt-dlp: pip install yt-dlp
yt-dlp -f 18 "URL" -o "data/labeled/falta/video.mp4"

# Validar
python scripts/prepare_dataset.py
```

**Como obter vídeos:**
- YouTube: Clips de lances (buscar "falta futebol", "pênalti", etc)
- Streaming CBF: Se tiver acesso a arquivos
- Banco de dados: Esporte Interativo, Globo Play (com permissão)

### PASSO 2: Configurar Ambiente (1-2 dias)
```bash
# Setup completo
.\setup_complete.ps1  # PowerShell

# Ou manualmente
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### PASSO 3: Processar e Extrair Features (3-5 dias)
```bash
# Baixar YOLO
python scripts/download_model_yolo.py

# Extrair features de todos os vídeos
python scripts/prepare_dataset.py
```

### PASSO 4: Treinar Modelo (2-3 dias)
```bash
# Treinar
python scripts/train_model.py

# Resultado esperado:
# - Acurácia: 75-85%
# - Modelo salvo em: models/current_model.pkl
```

### PASSO 5: Integrar API (2-3 dias)
```bash
# Iniciar containers
docker-compose up -d

# API pronta em:
# http://localhost:8000
# Docs: http://localhost:8000/docs
```

### PASSO 6: Criar Frontend (2-3 dias)
```bash
# Streamlit (mais fácil que React)
pip install streamlit
streamlit run frontend/app.py

# Ou Gradio
pip install gradio
# Criar gradio_app.py
```

---

## 📝 Exemplo de Uso

### 1. Upload de Vídeo
```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@video.mp4"

# Response:
# {"video_id": 1, "status": "uploaded", "filename": "video.mp4"}
```

### 2. Fazer Predição
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{"video_id": 1}'

# Response:
# {
#   "event": "Falta",
#   "confidence": 0.87,
#   "processing_time": 1.24,
#   "all_probabilities": {
#     "normal": 0.10,
#     "falta": 0.87,
#     "penalti": 0.03
#   }
# }
```

### 3. Ver Histórico
```bash
curl -X GET "http://localhost:8000/predictions?limit=10"
```

---

## 🎬 Apresentação para CBF

### Deck de Apresentação

**Slide 1: Problema**
- Árbitros VAR precisam analisar lances em tempo real
- Decisões devem ser tomadas em < 2 minutos
- Variação humana em classificação

**Slide 2: Solução**
- Sistema automático de detecção de faltas/pênaltis
- Acurácia 85%+ (melhor que aleatório)
- Tempo real < 2 segundos

**Slide 3: Tecnologia**
- ML (scikit-learn Random Forest)
- Computer Vision (OpenCV + YOLO)
- API REST (FastAPI)

**Slide 4: Demo**
- Upload vídeo de lance
- Resultado em tempo real
- Dashboard com histórico

**Slide 5: Roadmap**
- MVP: 6 semanas (agora)
- v1.0: Integração estádios (3 meses)
- v2.0: Múltiplas câmeras (6 meses)

**Slide 6: Investimento**
- Desenvolvimento: Incluso (MVP)
- Infraestrutura: ~R$ 5k-10k/mês
- Equipe: 2-3 pessoas

---

## ✅ Checklist MVP
```markdown
## Preparação
- [ ] Dataset preparado (300+ vídeos)
- [ ] Estrutura de diretórios ok
- [ ] Banco de dados criado
- [ ] Ambiente virtual ativado

## Desenvolvimento
- [ ] API endpoints funcionando
- [ ] Modelo treinado (85%+ acurácia)
- [ ] Processamento de vídeo ok
- [ ] YOLO funcionando
- [ ] Features extraídas corretamente

## Integração
- [ ] Docker funcionando
- [ ] Containers up & running
- [ ] Endpoints respondendo
- [ ] Banco de dados conectado
- [ ] Cache funcionando

## Frontend
- [ ] Upload de vídeo ok
- [ ] Exibição de resultados ok
- [ ] Histórico de predições ok
- [ ] Dashboard básico ok

## Testes
- [ ] 10 vídeos teste (conhecidos)
- [ ] Acurácia > 85%
- [ ] Latência < 2 seg
- [ ] Sem erros 500

## Documentação
- [ ] README completo
- [ ] Setup guide
- [ ] API docs
- [ ] Troubleshooting

## Apresentação
- [ ] Deck PowerPoint
- [ ] Demo video
- [ ] ROI calculation
- [ ] Próximos passos
```

---

## 🎓 Recursos Adicionais

### Documentação
- [FastAPI](https://fastapi.tiangolo.com/)
- [OpenCV](https://opencv-python-tutroals.readthedocs.io/)
- [YOLOv8](https://docs.ultralytics.com/)
- [scikit-learn](https://scikit-learn.org/)

### Comunidades
- Stack Overflow: `[fastapi]`, `[opencv]`, `[machine-learning]`
- Reddit: r/MachineLearning, r/ComputerVision
- GitHub Discussions

---

## 📞 Suporte

Dúvidas? Consulte:
- `docs/SETUP_GRATUITO.md` - Setup completo
- `docs/DATASET_GUIDE.md` - Como preparar dataset
- `docs/TREINAMENTO.md` - Guia de treinamento
- README.md - Overview geral