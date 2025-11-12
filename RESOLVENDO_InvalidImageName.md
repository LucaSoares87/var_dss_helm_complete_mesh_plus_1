# 🚨 GUIA: RESOLVENDO "InvalidImageName" NO VAR DSS

## 📋 DIAGNOSTICO DO PROBLEMA

A imagem mostra:
```
var-dsscorbe-*56c8d5d55-cqqk5    0/1    InvalidImageName    8    37m
var-dsscorbe-*56c8d5d55-tahx7    0/1    InvalidImageName    8    37m
vision-5*c05b94d9-znhbc          0/1    InvalidImageName    0    26s
```

### Possíveis Causas:
1. ❌ Imagem Docker não existe no registry
2. ❌ Nome da imagem está inválido/malformado
3. ❌ Registry não está acessível
4. ❌ imagePullSecrets ausentes (registry privado)
5. ❌ Dockerfile não existe/não foi buildado

---

## ✅ SOLUÇÃO COMPLETA (7 PASSOS)

### PASSO 1: Verificar o erro específico no cluster
```bash
kubectl describe pod var-dsscorbe-*56c8d5d55-cqqk5 -n var-maracana
```

### PASSO 2: Criar o Dockerfile

Use o arquivo **01_Dockerfile** fornecido anteriormente.

### PASSO 3: Build da imagem Docker local
```bash
cd /caminho/para/var_dss_helm_complete_mesh_plus

docker build -t var-dss-api:1.0.0 .

docker run -it -p 8000:8000 var-dss-api:1.0.0

curl http://localhost:8000/health
```

### PASSO 4: Publicar imagem no Registry

#### OPÇÃO A: Docker Hub (Mais Fácil)
```bash
docker login

docker tag var-dss-api:1.0.0 seu-username/var-dss-api:1.0.0

docker push seu-username/var-dss-api:1.0.0
```

#### OPÇÃO B: AWS ECR
```bash
aws ecr create-repository --repository-name var-dss-api --region us-east-1

aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin 632547464.dkr.ecr.us-east-1.amazonaws.com

docker tag var-dss-api:1.0.0 \
  632547464.dkr.ecr.us-east-1.amazonaws.com/var-dss-api:1.0.0

docker push 632547464.dkr.ecr.us-east-1.amazonaws.com/var-dss-api:1.0.0
```

#### OPÇÃO C: GitHub Container Registry
```bash
echo $GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin

docker tag var-dss-api:1.0.0 ghcr.io/lucasoares87/var-dss-api:1.0.0

docker push ghcr.io/lucasoares87/var-dss-api:1.0.0
```

### PASSO 5: Atualizar values.yaml

Editar **06_values.yaml**:
```yaml
image:
  registry: ghcr.io                    # ← Seu registry
  repository: seu-username/var-dss-api # ← Seu username
  tag: "1.0.0"
```

### PASSO 6: Configurar imagePullSecrets (se privado)
```bash
kubectl create secret docker-registry registry-credentials \
  --docker-server=docker.io \
  --docker-username=seu-username \
  --docker-password=seu-password \
  --docker-email=seu-email@example.com \
  -n var-maracana
```

### PASSO 7: Deploy Helm atualizado
```bash
helm upgrade --install var-dss charts/var-dss \
  -n var-maracana --create-namespace \
  -f charts/var-dss/values.yaml \
  --wait \
  --timeout 5m

kubectl get pods -n var-maracana

kubectl logs deployment/var-dss-api -n var-maracana
```

---

## 🔍 TROUBLESHOOTING

### Erro: `image pull backoff`
```bash
kubectl logs pod/<pod-name> -n var-maracana
kubectl describe pod/<pod-name> -n var-maracana
```

### Erro: `CrashLoopBackOff`
```bash
docker run -it var-dss-api:1.0.0 /bin/bash
# Testar aplicação localmente
```

### Erro: `Unauthorized`
```bash
kubectl delete secret registry-credentials -n var-maracana
kubectl create secret docker-registry registry-credentials \
  --docker-server=seu-registry \
  --docker-username=seu-user \
  --docker-password=seu-password \
  -n var-maracana
```