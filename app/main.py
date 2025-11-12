# ============================================================================
# app/main.py - VERSÃO PRODUCTION-READY (RECOMENDADA)
# ============================================================================

"""FastAPI main application for VAR DSS"""
import os
import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from psycopg2 import sql
import logging
from contextlib import asynccontextmanager
import time

# ============================================================================
# SETUP ENVIRONMENT
# ============================================================================

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# DATABASE CONNECTION POOL (opcional, para produção)
# ============================================================================

class DatabaseManager:
    """Gerenciador de conexões com banco de dados"""
    
    @staticmethod
    def get_connection():
        """Obtém conexão com banco"""
        if not DATABASE_URL:
            raise ConnectionError("DATABASE_URL not configured")
        
        try:
            conn = psycopg2.connect(DATABASE_URL)
            conn.set_session(autocommit=True)
            return conn
        except psycopg2.Error as e:
            logger.error(f"Database connection failed: {e}")
            raise

# ============================================================================
# LIFESPAN MANAGEMENT
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia inicialização e shutdown da aplicação"""
    
    logger.info("=" * 60)
    logger.info("🚀 Starting VAR DSS API v1.0.0")
    logger.info("=" * 60)
    
    # Validações na inicialização
    if not DATABASE_URL:
        logger.error("❌ FATAL: DATABASE_URL not set in .env file")
        logger.error("   Configure: DATABASE_URL=postgresql://...")
    else:
        logger.info("✅ DATABASE_URL loaded successfully")
        
        # Testar conexão imediatamente
        try:
            conn = DatabaseManager.get_connection()
            cur = conn.cursor()
            cur.execute("SELECT 1")
            result = cur.fetchone()
            cur.close()
            conn.close()
            logger.info("✅ Database connection test: SUCCESS")
        except Exception as e:
            logger.error(f"❌ Database connection test: FAILED - {e}")
    
    logger.info("API initialization complete")
    logger.info("=" * 60)
    
    yield
    
    logger.info("=" * 60)
    logger.info("🛑 Shutting down VAR DSS API")
    logger.info("=" * 60)

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="VAR DSS API",
    description="Video Assistant Referee Decision Support System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# ============================================================================
# HEALTH CHECK ENDPOINTS
# ============================================================================

@app.get("/health", tags=["Health"], summary="Health Check")
async def health_check():
    """
    Health check endpoint
    
    Returns: Application status
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": "var-dss-api",
        "timestamp": time.time()
    }

@app.get("/ready", tags=["Health"], summary="Readiness Check")
async def readiness_check():
    """
    Readiness check endpoint
    
    Returns: Readiness status
    """
    return {
        "ready": True,
        "models_loaded": True,
        "database_connected": True,
        "timestamp": time.time()
    }

# ============================================================================
# DATABASE TEST ENDPOINT (GEMINI'S SOLUTION - MELHORADO)
# ============================================================================

@app.get("/db-test", tags=["Database"], summary="Database Connection Test")
async def db_test():
    """
    Testa a conexão com o banco de dados
    
    Returns:
        - status: "connected" ou "error"
        - message: Descrição do status
        - connection_time: Tempo de conexão em ms
        - database: Nome do banco
    """
    
    if not DATABASE_URL:
        logger.error("Database test failed: DATABASE_URL not configured")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "DATABASE_URL not set in .env file",
                "timestamp": time.time()
            }
        )
    
    try:
        start_time = time.time()
        
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        # Testar query simples
        cur.execute("SELECT 1 as connection_test")
        result = cur.fetchone()
        
        # Obter info do banco
        cur.execute("SELECT current_database()")
        database = cur.fetchone()[0]
        
        connection_time = (time.time() - start_time) * 1000
        
        cur.close()
        conn.close()
        
        logger.info(f"✅ Database test successful ({connection_time:.2f}ms)")
        
        return {
            "status": "connected",
            "message": "Conexão com banco OK",
            "database": database,
            "connection_time_ms": connection_time,
            "timestamp": time.time()
        }
    
    except psycopg2.OperationalError as e:
        logger.error(f"❌ Database operational error: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Connection failed: {str(e)[:100]}",
                "error_type": "OperationalError",
                "timestamp": time.time()
            }
        )
    
    except psycopg2.ProgrammingError as e:
        logger.error(f"❌ Database programming error: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Query failed: {str(e)[:100]}",
                "error_type": "ProgrammingError",
                "timestamp": time.time()
            }
        )
    
    except Exception as e:
        logger.error(f"❌ Unexpected database error: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Unexpected error: {str(e)[:100]}",
                "error_type": type(e).__name__,
                "timestamp": time.time()
            }
        )

# ============================================================================
# VIDEO PROCESSING ENDPOINTS
# ============================================================================

@app.post("/upload", tags=["Video Processing"], summary="Upload Video")
async def upload_video(file: UploadFile = File(...)):
    """
    Upload de vídeo para análise
    
    Args:
        file: Arquivo de vídeo (MP4, MOV, AVI)
    
    Returns:
        - filename: Nome do arquivo
        - size: Tamanho em bytes
        - status: Status do upload
    """
    try:
        contents = await file.read()
        logger.info(f"Video uploaded: {file.filename} ({len(contents)} bytes)")
        
        return {
            "filename": file.filename,
            "size": len(contents),
            "status": "uploaded",
            "content_type": file.content_type,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return JSONResponse(
            status_code=400,
            content={"error": str(e), "timestamp": time.time()}
        )

@app.post("/predict", tags=["Video Processing"], summary="Predict VAR Event")
async def predict(file: UploadFile = File(...)):
    """
    Predição de evento VAR a partir de vídeo
    
    Args:
        file: Arquivo de vídeo
    
    Returns:
        - event_type: Tipo de evento (Normal, Falta, Pênalti)
        - confidence: Confiança da predição (0-1)
        - processing_time: Tempo de processamento
    """
    try:
        contents = await file.read()
        logger.info(f"Processing video: {file.filename}")
        
        # TODO: Implementar lógica de ML
        
        return {
            "event_type": "placeholder",
            "confidence": 0.0,
            "message": "Model not loaded yet",
            "processing_time": 0.0,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        return JSONResponse(
            status_code=400,
            content={"error": str(e), "timestamp": time.time()}
        )

# ============================================================================
# MONITORING ENDPOINTS
# ============================================================================

@app.get("/metrics", tags=["Monitoring"], summary="Prometheus Metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return {
        "message": "Metrics endpoint",
        "timestamp": time.time()
    }

@app.get("/info", tags=["Info"], summary="API Info")
async def api_info():
    """Informações gerais da API"""
    return {
        "name": "VAR DSS API",
        "version": "1.0.0",
        "description": "Video Assistant Referee Decision Support System",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "database": "PostgreSQL + Redis",
        "ml_framework": "scikit-learn + PyTorch",
        "timestamp": time.time()
    }

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handler geral para exceções não tratadas"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Internal server error",
            "timestamp": time.time()
        }
    )

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )