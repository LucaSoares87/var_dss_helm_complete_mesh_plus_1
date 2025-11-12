# ============================================================================
# scripts/download_model_yolo.py - Download automático de YOLO
# Ferramentas: ultralytics (gratuito)
# ============================================================================

"""
Script para baixar modelo YOLO
Executar: python scripts/download_model_yolo.py
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def download_yolo_model():
    """Baixa modelo YOLO mais recente"""
    
    try:
        logger.info("🚀 Baixando modelo YOLO...")
        
        from ultralytics import YOLO
        
        # Modelo mais leve (ideal para MVP)
        model_name = os.getenv("YOLO_MODEL", "yolov8n.pt")
        
        logger.info(f"Modelo: {model_name}")
        
        # Isto vai baixar automaticamente
        model = YOLO(model_name)
        
        logger.info(f"✅ Modelo {model_name} baixado com sucesso!")
        
        # Testar modelo
        logger.info("🧪 Testando modelo...")
        
        # Criar dummy image
        import numpy as np
        import cv2
        
        dummy_img = np.zeros((640, 480, 3), dtype=np.uint8)
        results = model(dummy_img, verbose=False)
        
        logger.info("✅ Modelo funcionando corretamente!")
        
        return True
    
    except ImportError:
        logger.error("❌ ultralytics não instalado")
        logger.info("   Instalar: pip install ultralytics")
        return False
    
    except Exception as e:
        logger.error(f"❌ Erro ao baixar YOLO: {e}")
        return False

if __name__ == "__main__":
    success = download_yolo_model()
    exit(0 if success else 1)