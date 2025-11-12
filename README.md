# VAR DSS — Helm Complete + Mesh CRDs (PLUS)
Data: 2025-10-19

Inclui TUDO para encerrar a fase de design: mTLS STRICT, AuthorizationPolicy deny-by-default, **políticas por rota** (/predict),
**canário/mirror só em /predict**, ServiceEntry para S3/MinIO, **namespaces por estádio**, dashboards Grafana RED+Tracing, e scripts PowerShell.

## Implantação (PowerShell)
```powershell
# Exemplo Maracanã (namespace: var-maracana)
helm upgrade --install var-dss charts/var-dss `
  -n var-maracana --create-namespace `
  -f charts/var-dss/values.yaml `
  -f charts/var-dss/values-stadium-maracana.yaml

# Ajustar canário só em /predict para 25%
helm upgrade --install var-dss charts/var-dss -n var-maracana --set mesh.traffic.canaryWeightPredict=25

# Ativar shadow (mirror) em /predict
helm upgrade --install var-dss charts/var-dss -n var-maracana --set mesh.traffic.mirrorPredict=true
```
## Zero-Trust
- mTLS STRICT no namespace do estádio (PeerAuthentication).
- AuthorizationPolicy **deny-by-default** + regras específicas: `/predict`, `/health`, `/metrics`.
- NetworkPolicy default-deny (K8s) para camada adicional.
- Segredos via Vault Agent (sem plaintext).

## Resiliência e Controle de Tráfego
- Canary/mirror **somente** em `/predict`.
- Circuit breaking, retries/backoff, timeouts e outlier detection.
- Egress controlado para S3/MinIO (ServiceEntry).

## Dashboards
- Grafana JSON: `charts/var-dss/dashboards/var_api_red.json` (rate/errors/duration por rota + tracing).

> Este pacote fecha a “melhoria definitiva” que você solicitou — pronto para **subir, testar e simular**.
