# 🚀 SETUP COMPLETO - VAR DSS (Otimizado)

## Requisitos
- Python 3.9+
- PowerShell 5.1+ / 7+
- (Opcional) FFmpeg (`winget install Gyan.FFmpeg`)
- Para Kubernetes: Docker Desktop + kubectl + Helm + Istio

## Execução local
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements_updated.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Ou use:
```powershell
.\scripts\simular_realtime.ps1
```

## Testes e2e (SLA p95 < 120ms)
```powershell
.\scripts\run_e2e.ps1
```

## Grafana
Importe `dashboards/grafana_var_red_routes.json` (Prometheus precisa coletar `/metrics`).

## Istio (produção)
Aplique os manifests em `charts/var-dss/templates/` (Gateway, VirtualService, DestinationRule, PeerAuthentication, AuthorizationPolicy, ServiceEntry).
