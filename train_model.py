# ============================================================================
# scripts/train_model.py - Treina modelo com dataset preparado
# Executar: python scripts/train_model.py
# ============================================================================

"""
Script de treinamento completo
1. Carrega vídeos do dataset
2. Extrai features
3. Treina modelo
4. Salva versão do modelo
5. Registra metadata no banco
"""

import os
import sys
import logging
import json
from pathlib import Path
from typing import Tuple, List
import numpy as np
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import execute_values

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Adicionar app ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.video_processor import VideoProcessor
from app.models_manager import ModelManager

class ModelTrainer:
    """Treina modelo com dataset"""
    
    def __init__(self):
        self.processor = VideoProcessor()
        self.manager = ModelManager()
        self.data_dir = Path("./data/labeled")
    
    def load_dataset(self) -> Tuple[np.ndarray, np.ndarray]:
        """Carrega todos os vídeos e features do dataset"""
        
        logger.info("📂 Carregando dataset...")
        
        X = []
        y = []
        
        classes = {"normal": 0, "falta": 1, "penalti": 2}
        
        for class_name, class_id in classes.items():
            class_dir = self.data_dir / class_name
            
            if not class_dir.exists():
                logger.warning(f"⚠️ Diretório não existe: {class_dir}")
                continue
            
            video_files = list(class_dir.glob("*.mp4"))
            video_files.extend(class_dir.glob("*.mov"))
            video_files.extend(class_dir.glob("*.avi"))
            
            logger.info(f"   Processando {class_name}: {len(video_files)} vídeos")
            
            for video_file in video_files:
                try:
                    logger.info(f"     ▸ {video_file.name}")
                    
                    # Processar vídeo
                    result = self.processor.process_video_complete(str(video_file))
                    
                    # Extrair features
                    features = self._extract_features_from_result(result)
                    
                    X.append(features)
                    y.append(class_id)
                
                except Exception as e:
                    logger.error(f"     ✗ Erro: {e}")
                    continue
        
        X = np.array(X)
        y = np.array(y)
        
        logger.info(f"✅ Dataset carregado: {len(X)} amostras")
        
        return X, y
    
    def _extract_features_from_result(self, result: dict) -> np.ndarray:
        """Extrai features de um resultado de processamento"""
        
        features = []
        
        # Optical flow features
        of = result["features"].get("optical_flow", {})
        features.extend([
            of.get("mean_magnitude", 0),
            of.get("max_magnitude", 0),
            of.get("count", 0) / max(result["total_frames_extracted"], 1)  # Taxa
        ])
        
        # Detection features
        det = result["features"].get("detections", {})
        features.extend([
            det.get("total_frames_with_detections", 0) / max(result["total_frames_extracted"], 1),
            det.get("avg_objects_per_frame", 0)
        ])
        
        # Color features
        col = result["features"].get("color", {})
        if "mean_histogram" in col:
            features.extend(col["mean_histogram"])
        
        # Edge features
        edge = result["features"].get("edges", {})
        features.extend([
            edge.get("mean_edge_density", 0),
            edge.get("max_edge_count", 0)
        ])
        
        # Adicionar padding se necessário
        while len(features) < 50:
            features.append(0)
        
        return np.array(features[:50])  # Limitar a 50 features
    
    def train(self):
        """Executa treinamento completo"""
        
        logger.info("=" * 50)
        logger.info("🚀 INICIANDO TREINAMENTO")
        logger.info("=" * 50)
        
        # 1. Carregar dataset
        X, y = self.load_dataset()
        
        if len(X) == 0:
            logger.error("❌ Dataset vazio!")
            return False
        
        # 2. Treinar modelo
        logger.info("\n🧠 Treinando modelo...")
        metrics = self.manager.train_model(X, y)
        
        # 3. Registrar no banco (opcional)
        self._register_model_in_db(metrics)
        
        # 4. Gerar relatório
        self._print_training_report(metrics)
        
        logger.info("\n✅ TREINAMENTO CONCLUÍDO!")
        
        return True
    
    def _register_model_in_db(self, metrics: dict):
        """Registra modelo no banco de dados"""
        
        try:
            conn = psycopg2.connect(
                os.getenv("DATABASE_URL")
            )
            cur = conn.cursor()
            
            from datetime import datetime
            
            query = """
            INSERT INTO models 
            (version, model_type, accuracy, precision, recall, f1_score, training_samples, validation_samples, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            version = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            cur.execute(query, (
                f"1.0.0-{version}",
                "random_forest",
                metrics["val_accuracy"],
                metrics["precision"],
                metrics["recall"],
                metrics["f1_score"],
                metrics["train_samples"],
                metrics["val_samples"],
                True
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("✅ Modelo registrado no banco de dados")
        
        except Exception as e:
            logger.warning(f"⚠️ Não foi possível registrar no banco: {e}")
    
    def _print_training_report(self, metrics: dict):
        """Imprime relatório de treinamento"""
        
        report = f"""
╔════════════════════════════════════════╗
║     RELATÓRIO DE TREINAMENTO           ║
╚════════════════════════════════════════╝

Métricas:
  Training Accuracy:   {metrics['train_accuracy']:.4f}
  Validation Accuracy: {metrics['val_accuracy']:.4f}
  Precision:           {metrics['precision']:.4f}
  Recall:              {metrics['recall']:.4f}
  F1-Score:            {metrics['f1_score']:.4f}

Amostras:
  Training:    {metrics['train_samples']}
  Validation:  {metrics['val_samples']}

Próximos passos:
  1. Testar com novo vídeo: 
     python app/main.py
     POST /predict + video

  2. Para mais detalhes, verifique:
     - models/metadata.json
     - Banco de dados (tabela: models)

════════════════════════════════════════
"""
        logger.info(report)

def main():
    trainer = ModelTrainer()
    success = trainer.train()
    exit(0 if success else 1)

if __name__ == "__main__":
    main()