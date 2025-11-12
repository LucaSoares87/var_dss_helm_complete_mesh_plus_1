# 🚀 VAR DSS - Guia de Operações & Runbooks

**Data**: 2025-10-19 | **Versão**: 1.0.0 | **Status**: Operations Ready

---

## 📋 Daily Health Check

```bash
#!/bin/bash
# Execute às 8 AM diariamente

check_pod_health() {
  local app=$1
  READY=$(kubectl get deployment $app -n var-maracana -o jsonpath='{.status.readyReplicas}')
  DESIRED=$(kubectl get deployment $app -n var-maracana -o jsonpath='{.spec.replicas}')
  [ "$READY" = "$DESIRED" ] && echo "✅ $app healthy" || echo "❌ $app NOT ready ($READY/$DESIRED)"
}

check_model_health() {
  ERROR_RATE=$(curl -s http://prometheus:9090/api/v1/query \
    --data-urlencode 'query=rate(var_dss_requests_total{status=~"5.."}[5m])' \
    | jq '.data.result[0].value[1]' | tr -d '"')
  
  if (( $(echo "$ERROR_RATE > 0.05" | bc -l) )); then
    echo "🚨 High error rate: $ERROR_RATE"
    return 1
  else
    echo "✅ Error rate healthy: $ERROR_RATE"
    return 0
  fi
}

check_pod_health "var-api"
check_pod_health "var-dsscore"
check_model_health
```

---

## 🔴 P0 Incident: System Down

**Response Time**: < 5 min | **RTO**: 15 min

```bash
# 1. DECLARE INCIDENT
curl -X POST https://incident.example.com/api \
  -d '{"severity":"P0","title":"VAR DSS DOWN"}'

# 2. PAGE ON-CALL
./notify-oncall.sh P0 "VAR DSS System Down"

# 3. QUICK CHECK
kubectl get pods -n var-maracana
kubectl get nodes
kubectl describe deployment var-api -n var-maracana

# 4. IF PODS CRASHED
kubectl logs deployment/var-dsscore -n var-maracana --tail=100

# 5. IF IMAGE ISSUE
# Check DockerHub/registry access

# 6. FORCE RESTART (last resort)
kubectl rollout restart deployment/var-api -n var-maracana
kubectl rollout restart deployment/var-dsscore -n var-maracana

# 7. VALIDATE
kubectl rollout status deployment/var-api -n var-maracana --timeout=5m
```

---

## 🟠 P1 Incident: High Error Rate > 10%

```bash
# 1. IDENTIFY AFFECTED SERVICE
curl -s http://prometheus:9090/api/v1/query \
  --data-urlencode 'query=sum(rate(var_dss_requests_total{status=~"5.."}[5m])) by (job)' | jq

# 2. CHECK LOGS
kubectl logs -n var-maracana deployment/var-dsscore --tail=200 | grep ERROR

# 3. CHECK DOWNSTREAM
kubectl get svc -n var-maracana
curl http://var-dsscore.var-maracana.svc.cluster.local:8100/health/ready

# 4. SCALE UP (immediate mitigation)
kubectl scale deployment var-dsscore --replicas=5 -n var-maracana

# 5. MONITOR
kubectl top pods -n var-maracana

# 6. IF STILL HIGH, CONSIDER ROLLBACK
./runbooks/rollback.sh var-maracana v1.2.0
```

---

## 📤 Model Promotion Workflow

### Stage 1: Development → Staging

```bash
MODEL_VERSION="1.3.2"
DATASET_VERSION="2025-10-19_v1.3"

# 1. Verify metrics
mlflow models get-uri --model-stage=None | head -1 > /tmp/model_uri.txt

# 2. Test model
python tests/model_validation.py --model-uri=$(cat /tmp/model_uri.txt)

# 3. Register in MLflow
mlflow models create-version \
  --name="var-handball-detector" \
  --source=$(cat /tmp/model_uri.txt) \
  --stage="Staging" \
  --description="v${MODEL_VERSION}"

# 4. Deploy to staging
helm upgrade var-dss charts/var-dss \
  -n var-staging \
  --set ml.model_version=$MODEL_VERSION

# 5. Smoke tests
pytest tests/integration/ --base-url=http://var-dss-staging:8000

echo "✅ Model promoted to Staging"
```

### Stage 2: Staging → Canary (10%)

```bash
# 1. Update weight
helm upgrade var-dss charts/var-dss \
  -n var-maracana \
  --set mesh.traffic.canaryWeightPredict=10

# 2. Enable mirror
helm upgrade var-dss charts/var-dss \
  -n var-maracana \
  --set mesh.traffic.mirrorPredict=true

# 3. Monitor 24 hours
for i in {1..24}; do
  sleep 1h
  ERROR_RATE=$(curl -s http://prometheus:9090/api/v1/query \
    --data-urlencode 'query=rate(var_dss_requests_total{status=~"5.."}[5m])' \
    | jq '.data.result[0].value[1]' | tr -d '"')
  
  if (( $(echo "$ERROR_RATE > 0.10" | bc -l) )); then
    echo "❌ Canary error rate too high. Aborting!"
    ./runbooks/rollback.sh var-maracana
    exit 1
  fi
done

echo "✅ Canary validation successful"
```

### Stage 3: Canary → Production (100%)

```bash
# 1. Gradual rollout
for weight in 25 50 75 100; do
  helm upgrade var-dss charts/var-dss \
    -n var-maracana \
    --set mesh.traffic.canaryWeightPredict=$weight
  
  sleep 10m
  
  # Check error rate
  ERROR_RATE=$(curl -s http://prometheus:9090/api/v1/query \
    --data-urlencode 'query=rate(var_dss_requests_total{status=~"5.."}[5m])' \
    | jq '.data.result[0].value[1]' | tr -d '"')
  
  if (( $(echo "$ERROR_RATE > 0.10" | bc -l) )); then
    ./runbooks/rollback.sh var-maracana
    exit 1
  fi
done

# 2. Update MLflow
mlflow models update-registered-model \
  --name="var-handball-detector" \
  --stage="Production"

echo "✅ Model $MODEL_VERSION now in Production"
```

---

## 🔄 Retraining Pipeline

```bash
#!/bin/bash
# trigger-retraining.sh

DATASET_VERSION=$(date +%Y-%m-%d)_v1.0

# 1. Check new labeled data
NEW_LABELS=$(psql -h postgres -U var_user -d var_db -t -c \
  "SELECT COUNT(*) FROM labeled_events WHERE created_at > NOW() - INTERVAL '1 day'")

if [ "$NEW_LABELS" -lt 500 ]; then
  echo "⚠️ Not enough labels ($NEW_LABELS < 500). Skipping."
  exit 0
fi

# 2. Export training data
python scripts/export_training_data.py \
  --output=./data/${DATASET_VERSION}_train.parquet \
  --split=0.7 \
  --version=$DATASET_VERSION

# 3. Trigger Airflow DAG
airflow dags trigger \
  --dag-id=var-dss-retraining-pipeline \
  --conf="{\"dataset_version\": \"$DATASET_VERSION\"}"

# 4. Monitor
while true; do
  STATUS=$(airflow dag-state var-dss-retraining-pipeline)
  echo "Status: $STATUS"
  
  [ "$STATUS" = "success" ] && break
  [ "$STATUS" = "failed" ] && exit 1
  
  sleep 30
done

echo "✅ Retraining completed"
```

---

## ↩️ Emergency Rollback

```bash
#!/bin/bash
# rollback.sh <namespace> [target-version]

NAMESPACE=${1:-"var-maracana"}
TARGET_VERSION=${2:-"previous"}

# Get current revision
CURRENT=$(kubectl rollout history deployment/var-api -n $NAMESPACE | tail -1 | awk '{print $1}')
TARGET_REVISION=$((CURRENT - 1))

# Rollback all deployments
for app in var-api var-dsscore var-vision; do
  kubectl rollout undo deployment/$app \
    -n $NAMESPACE \
    --to-revision=$TARGET_REVISION \
    --wait
done

# Verify
kubectl rollout status deployment/var-api -n $NAMESPACE --timeout=5m

echo "✅ Rolled back to revision $TARGET_REVISION"
```

---

## 📊 Monitoring Dashboard

**Grafana**: http://grafana:3000  
**Prometheus**: http://prometheus:9090  
**AlertManager**: http://alertmanager:9093

### Key Metrics
- `var_dss_prediction_latency_ms` (P95 < 1500ms)
- `var_dss_model_confidence` (avg > 0.70)
- `var_dss_requests_total` (error rate < 2%)
- `var_dss_feature_drift_detected` (watch for changes)

---

## 🆘 Escalation Matrix

| Severity | Response Time | Escalation Path |
|----------|---|---|
| **P0** | 5 min | Eng → Lead → VP |
| **P1** | 15 min | Eng → Lead |
| **P2** | 1 hour | Eng |

---

**Next**: Ler `03-COMPLETE-INDEX.md`