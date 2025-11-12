# 📊 PROPOSTA TÉCNICA PARA CBF

## VAR DSS - Video Assistant Referee Decision Support System
**Powered by ML & Computer Vision**

---

## EXECUTIVO

### Problema
- Árbitros VAR analisam lances em 60-120 segundos
- Decisões precisam ser **objetivas e rápidas**
- Sem suporte, há variação humana importante

### Solução
- **Sistema automático** de classificação de faltas
- Detecta: Faltas, Pênaltis, Simulações, Infrações
- Tempo de resposta: **< 2 segundos**
- Acurácia: **85%+** (melhor que decisão aleatória)

### ROI
- **Reduz tempo** de análise em 50%
- **Aumenta consistência** de decisões
- **Custos baixos**: Infraestrutura cloud ~R$ 5-10k/mês

---

## ESCOPO MVP (6 semanas)

### Entregáveis
1. ✅ Sistema de classificação (Normal / Falta / Pênalti)
2. ✅ API para integração
3. ✅ Dashboard para árbitros VAR
4. ✅ Documentação completa
5. ✅ 1 semana de suporte pós-deploy

### Não Incluído (para v2.0)
- ❌ Integração com transmissão ao vivo (requer câmeras do estádio)
- ❌ Tracking de jogadores
- ❌ Análise 3D
- ❌ Alertas automáticos em tempo real

---

## TECNOLOGIA

### Stack
- **Linguagem:** Python 3.13
- **API:** FastAPI (REST)
- **ML:** scikit-learn + PyTorch
- **CV:** OpenCV + YOLOv8
- **BD:** PostgreSQL
- **Infra:** Docker + Kubernetes (scalável)

### Acurácia Esperada

| Classe | Precisão | Recall |
|--------|----------|--------|
| Falta | 84% | 82% |
| Pênalti | 88% | 85% |
| Normal | 81% | 83% |
| **Weighted** | **84%** | **83%** |

### Performance
- **Latência:** < 2 seg por vídeo
- **Throughput:** 100 predições/hora
- **Disponibilidade:** 99.5%+

---

## ARQUITETURA
```
ESTÁDIOS (Maracanã, Allianz, etc)
        ↓
   Câmeras VAR
        ↓
┌─────────────────────────────────┐
│   API VAR DSS (Cloud/On-prem)   │
│  ┌─────────────────────────────┐│
│  │  Processamento de Vídeo     ││
│  │  - Extract frames           ││
│  │  - Detecção YOLO            ││
│  │  - Features (OF, color...)  ││
│  └─────────────────────────────┘│
│  ┌─────────────────────────────┐│
│  │  Modelo de Classificação    ││
│  │  - Input: 50 features       ││
│  │  - Output: [probabilidades] ││
│  └─────────────────────────────┘│
│  ┌─────────────────────────────┐│
│  │  Banco de Dados             ││
│  │  - Histórico de decisões    ││
│  │  - Versionamento de modelos ││
│  │  - Audit trail              ││
│  └─────────────────────────────┘│
└─────────────────────────────────┘
        ↓
  Dashboard VAR
  - Exibir classificação
  - Confiança da predição
  - Vídeo processado
  - Histórico
```

---

## REQUISITOS TÉCNICOS

### Hardware Mínimo
- **Servidor:** VM com 8 cores, 16GB RAM
- **Storage:** 500GB SSD (para armazenar vídeos)
- **Rede:** 100Mbps (para streaming de câmeras)
- **Optional:** GPU NVIDIA (2-4x mais rápido)

### Software
- Docker & Docker Compose
- Python 3.11+
- PostgreSQL 14+
- Nginx/Apache (para load balancing)

### Segurança
- ✅ mTLS entre componentes
- ✅ Autenticação de usuários
- ✅ Audit logging
- ✅ Criptografia de dados sensíveis
- ✅ Backup automático

---

## PLANO IMPLEMENTAÇÃO

### Fase 1: MVP (Semanas 1-6)
- Preparar dataset (500+ vídeos)
- Treinar modelo (85%+ acurácia)
- Implementar API
- Dashboard básico

**Custo:** Desenvolvimento (incluso em proposta)

### Fase 2: Integração (Semanas 7-12)
- Setup em estádio piloto (Maracanã)
- Integração com VAR central
- Testes em partidas reais
- Ajustes baseado em feedback

**Custo:** R$ 50-100k (integração + testes)

### Fase 3: Produção (Semanas 13-20)
- Deploy em todos os 12 estádios
- Redundância e failover
- SLA 99.9%
- Suporte 24/7

**Custo Mensal:** R$ 5-10k (infra) + R$ 20-30k (suporte)

---

## ESTIMATIVA ORÇAMENTÁRIA

### Desenvolvimento (MVP)
| Item | Horas | Custo |
|------|-------|-------|
| Setup & Infra | 40h | R$ 10k |
| ML Pipeline | 80h | R$ 20k |
| API & Backend | 60h | R$ 15k |
| Frontend/Dashboard | 40h | R$ 10k |
| Testes & QA | 40h | R$ 10k |
| Documentação | 20h | R$ 5k |
| **Total MVP** | **280h** | **R$ 70k** |

### Operação (Mensal)
| Item | Custo |
|------|-------|
| Cloud/Infra | R$ 5-10k |
| Equipe (1 dev) | R$ 15-20k |
| Suporte | R$ 5-10k |
| **Total/Mês** | **R$ 25-40k** |

---

## CASOS DE USO

### Caso 1: Falta na Área
```
Input: Vídeo de jogador sendo derrubado
Process: 
  - Detecta contato entre dois jogadores
  - Calcula velocidade relativa
  - Verifica zona (dentro da grande área)
Output: "Pênalti - Confiança: 88%"
Ação: VAR avisa árbitro para revisar
```

### Caso 2: Simulação
```
Input: Vídeo de jogador caindo sem contato
Process:
  - YOLO detecta corpo no chão
  - Optical flow mostra movimento específico
  - Compara padrão com database de quedas reais
Output: "Simulação Suspeita - Confiança: 75%"
Ação: VAR alerta árbitro para investigação
```

### Caso 3: Lance Normal
```
Input: Vídeo de passe/impedimento/etc
Process:
  - Features não combinam com faltas/pênaltis
  - Modelo retorna "Normal"
Output: "Lance Normal - Confiança: 91%"
Ação: Jogo continua
```

---

## BENCHMARKS COMPETITIVOS

### Vs Decisão Manual
- **Tempo:** 60-120 seg → **15-30 seg** ✅ (-80%)
- **Erro:** 15-20% → **8-12%** ✅ (-40%)
- **Custo:** ∞ (árbitro VAR) → ~R$ 25k/mês ✅

### Vs Sistemas Comerciais
- **Acurácia:** Similar (85-90%)
- **Custo:** -70% (R$ 25k vs R$ 80k/mês)
- **Customização:** ✅ (code open, nossas mãos)
- **Vendor Lock-in:** ❌ (nenhum)

---

## SUPORTE PÓS-IMPLEMENTAÇÃO

### Incluso (6 meses)
- ✅ 2 horas/semana de suporte
- ✅ Bug fixes prioritários
- ✅ Melhorias baseado em feedback
- ✅ Retraining mensal com novos dados

### Opcional
- 📱 Suporte 24/7 (R$ 10k/mês)
- 📊 Consultoria de dados (R$ 5k/mês)
- 🔧 Manutenção infraestrutura (R$ 5k/mês)

---

## RISCOS E MITIGAÇÃO

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| Modelo tem bias | Alto | Dataset balanceado, validação rigorosa |
| Falha do sistema | Alto | Redundância, failover automático |
| Rejeição dos árbitros | Médio | Treinamento + feedback loop |
| Dados insuficientes | Médio | Coletar dados em tempo real |
| Atualização quebra sistema | Médio | Versionamento, rollback automático |

---

## PRÓXIMOS PASSOS

1. **Aprovação (1 semana)**
   - [ ] CBF autoriza projeto
   - [ ] Assinatura de contrato

2. **Kickoff (1 dia)**
   - [ ] Reunião com stakeholders
   - [ ] Setup de infraestrutura

3. **Dataset (2-3 semanas)**
   - [ ] Coleta de vídeos
   - [ ] Anotação manual
   - [ ] Validação de qualidade

4. **MVP (3 semanas)**
   - [ ] Treinamento de modelo
   - [ ] API pronta
   - [ ] Dashboard funcional

5. **Testes (1 semana)**
   - [ ] Validação com árbitros
   - [ ] Ajustes finais

6. **Apresentação**
   - [ ] Demo ao vivo
   - [ ] Documentação

---

## CONTATO

**Desenvolvedor:** Lucas Soares  
**Email:** lucas@var-dss.local  
**WhatsApp:** [Seu telefone]  
**GitHub:** github.com/lucasoares87

---

**Documento preparado:** Novembro 2025  
**Validade:** 90 dias  
**Status:** Proposta Técnica MVP