# Multi-stage build: Reduz tamanho final em ~70%
# Stage 1: Build environment
FROM python:3.13-slim as builder

WORKDIR /build

# Instalar dependências de build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Criar wheel de dependências (cache-friendly)
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /build/wheels -r requirements.txt

# Stage 2: Runtime
FROM python:3.13-slim

WORKDIR /app

# Metadata
LABEL maintainer="VAR DSS Team <devops@var-dss.local>"
LABEL description="VAR DSS - Video Assistant Referee Decision Support System"
LABEL version="1.0.0"

# Instalar apenas dependências de runtime (sem build-essential, git, etc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    tini \
    && rm -rf /var/lib/apt/lists/*

# Criar usuário não-root (security best practice)
RUN useradd -m -u 1000 -s /sbin/nologin var-dss

# Copiar wheels do builder
COPY --from=builder /build/wheels /wheels

# Copiar requirements para referência
COPY requirements.txt .

# Instalar dependências do requirements
RUN pip install --no-cache /wheels/*

# Copiar código da aplicação
COPY --chown=var-dss:var-dss app/ ./app/
COPY --chown=var-dss:var-dss config/ ./config/
COPY --chown=var-dss:var-dss models/ ./models/

# Mudar para usuário não-root
USER var-dss

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Usar tini como PID 1 (para tratar sinais corretamente)
ENTRYPOINT ["/usr/bin/tini", "--"]

# Comando default
CMD ["python", "-m", "uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4", \
     "--log-level", "info"]

# Variáveis de build (opcional)
ARG BUILD_DATE
ARG VCS_REF
ARG VERSION=1.0.0

LABEL org.opencontainers.image.created=$BUILD_DATE \
      org.opencontainers.image.revision=$VCS_REF \
      org.opencontainers.image.version=$VERSION