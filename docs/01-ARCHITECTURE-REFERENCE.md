# 🏗️ VAR DSS - Arquitetura de Referência Completa

**Data**: 2025-10-19 | **Versão**: 1.0.0 | **Status**: Architecture Ready

---

## 📐 C4 - Nível 1: System Context

```
┌─────────────────────────────────────────────────────────────┐
│                     CAMPO DE FUTEBOL                         │
│   [CAM07] [CAM12] [CAM03] [CAM15]  ← Multiple RTSP Streams  │
└──────────────────┬──────────────────────────────────────────┘
                   │ RTSP over LAN (30 fps)
                   ▼
┌─────────────────────────────────────────────────────────────┐
│              VAR DSS - Sistema de Apoio à Decisão            │
│  (Machine Learning + Real-time Computer Vision)             │
│                                                              │
│  ┌─ Processamento de Vídeo (GPU)                            │
│  ├─ Detecção de Eventos (YOLOv8, Pose, Tracking)           │
│  ├─ Classificação de Infrações (LSTM + MLP)                │
│  ├─ Explicabilidade de Decisões (SHAP)                     │
│  └─ Gerenciamento de Modelos ML (MLflow)                   │
└──────────────────┬──────────────────────────────────────────┘
                   │ REST/WebSocket
                   ▼
┌─────────────────────────────────────────────────────────────┐
│    Interface do Árbitro de Vídeo (Tablet/Dashboard Web)     │
│  [Predição] [Câmeras Sugeridas] [Explicação] [Confiança]   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📐 C4 - Nível 2: Container Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                     KUBERNETES CLUSTER (Istio)                        │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐         │
│  │ VIDEO INGESTER │──│  REDIS STREAM  │──│ FEATURE STORE  │         │
│  │ (RTSP -> Frame)│  │ (Frame Queue)  │  │ (PostgreSQL)   │         │
│  └────────────────┘  └────────────────┘  └────────────────┘         │
│                                                                       │
│  ┌────────────────────────────────────────────────────┐              │
│  │         VAR DSS CORE (Python/FastAPI)             │              │
│  ├────────────────────────────────────────────────────┤              │
│  │ 1. Detection (YOLOv8) → Bboxes                    │              │
│  │ 2. Pose Est. (MediaPipe) → Keypoints              │              │
│  │ 3. Tracking (DeepSORT) → Track IDs                │              │
│  │ 4. Aggregation (LSTM-256) → Temporal embed        │              │
│  │ 5. Classification (MLP) → 6 classes               │              │
│  │ 6. Explainability (SHAP) → Feature importance     │              │
│  └────────────────────────────────────────────────────┘              │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐             │
│  │  VAR API     │  │ MLFLOW STORE │  │ AUDIT DB       │             │
│  │ (Decisions)  │  │ (Models)     │  │ (Compliance)   │             │
│  └──────────────┘  └──────────────┘  └────────────────┘             │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Pipeline End-to-End

### **INGESTION** (Real-time)
```
1. RTSP Feeds (30 fps × 4 câmeras)
   ↓
2. Frame extraction + NTP sync
   ↓
3. Redis Streams (FIFO queue)
   ↓
4. Feature Store metadata
```

### **PROCESSING** (Inference)
```
5. YOLOv8 Detector (100ms)
   ├─ Players, Ball, Referee
   └─ Bboxes + confidence
   
6. Pose Estimation (50ms)
   ├─ MediaPipe 17 keypoints
   └─ Key for handball detection
   
7. Tracking (30ms)
   ├─ DeepSORT with 25-frame history
   └─ Persistent Track IDs
   
8. LSTM Aggregator (80ms)
   ├─ 30 frames × features
   └─ 256-dim embedding
   
9. MLP Classifier (20ms)
   ├─ Embedding + context
   └─ 6 logits → softmax
   
10. SHAP Explainer (50ms)
    └─ Top 5 features contributing
```

### **OUTPUT** (Decisions)
```
11. Decision JSON
    ├─ Class + probability
    ├─ Suggested cameras
    ├─ Feature importance
    └─ Audit log entry

TOTAL LATENCY: ~475ms (acceptable for VAR)
```

---

## 🗄️ Feature Store Schema

```sql
-- Metadata
CREATE TABLE frames (
  frame_id TEXT PRIMARY KEY,
  stadium VARCHAR(50),
  camera_id VARCHAR(10),
  timestamp_utc BIGINT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- ML Features (aggregated)
CREATE TABLE aggregate_features (
  id SERIAL PRIMARY KEY,
  frame_id TEXT REFERENCES frames(frame_id),
  stadium VARCHAR(50),
  arm_velocity_m_s FLOAT,
  ball_proximity_m FLOAT,
  player_height_px INT,
  touch_height_m FLOAT,
  in_penalty_box BOOLEAN,
  label VARCHAR(30)  -- Ground truth
);

-- Predictions
CREATE TABLE predictions (
  id SERIAL PRIMARY KEY,
  frame_id TEXT REFERENCES frames(frame_id),
  class VARCHAR(30),
  confidence FLOAT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Audit log
CREATE TABLE audit_log (
  id SERIAL PRIMARY KEY,
  prediction_id INT REFERENCES predictions(id),
  arbiter_decision VARCHAR(30),
  feedback_value INT,  -- -1, 0, +1
  created_at TIMESTAMP DEFAULT NOW()
);
```

---

## 📊 Training Data Structure

```
Classes: 6
├─ handball_intentional (20%)
├─ handball_accidental (14%)
├─ penalty_correct (10%)
├─ foul (32%)
├─ simulation (10%)
└─ no_offense (14%)

Split:
├─ Training: 70% (8,750 samples)
├─ Validation: 15% (1,875 samples)
└─ Test: 15% (1,875 samples)

Cross-Validation: 5-fold stratified
```

---

## 🔗 Model Lifecycle (MLflow)

```
┌─ Experiment: "var-handball-detection"
│  ├─ Run 1: v1.0.0 (Production)
│  │  ├─ F1: 0.89
│  │  ├─ Latency: 245ms
│  │  └─ Status: ACTIVE
│  │
│  ├─ Run 2: v1.1.0 (Staging)
│  │  ├─ F1: 0.91
│  │  └─ Status: CANDIDATE
│  │
│  └─ Run 3: v1.2.0 (Development)
│     ├─ F1: 0.87
│     └─ Status: EXPERIMENTAL
```

---

## 🚀 Deployment Strategy

```
Development (Local)
    ↓ (5-fold CV >= 0.85)
Staging (K8s - 15% tráfego)
    ↓ (24h validação)
Canary (K8s - 10% tráfego)
    ↓ (24h monitoramento)
Production (K8s - 100% tráfego)
    ↓ (Se drift detectado)
Retraining (Automático)
```

---

## ✅ Componentes

- ✅ Video Ingestion
- ✅ Feature Store (PostgreSQL)
- ✅ YOLOv8 Detection
- ✅ MediaPipe Pose
- ✅ DeepSORT Tracking
- ✅ LSTM Aggregation
- ✅ MLP Classification
- ✅ SHAP Explainability
- ✅ MLflow Registry
- ✅ Prometheus Monitoring
- ✅ Istio Mesh
- ✅ Disaster Recovery

**Next**: Ler `02-OPERATIONS-GUIDE.md`