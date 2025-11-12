# ============================================================================
# app/models_manager.py - Gerenciador de Modelos ML (sklearn + torch)
# Ferramentas: scikit-learn, PyTorch, joblib
# ============================================================================

import os
import json
import logging
import joblib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import torch
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class ModelManager:
    """
    Gerencia ciclo de vida dos modelos
    - Treinamento
    - Inferência
    - Versionamento
    - Persistência
    """
    
    def __init__(self, model_dir: str = "./models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        
        self.current_model = None
        self.scaler = None
        self.model_metadata = {}
        self.model_type = "random_forest"  # sklearn para MVP
        
        self._load_current_model()
    
    def _load_current_model(self):
        """Carrega modelo atual se existir"""
        model_path = self.model_dir / "current_model.pkl"
        scaler_path = self.model_dir / "scaler.pkl"
        metadata_path = self.model_dir / "metadata.json"
        
        if model_path.exists() and scaler_path.exists():
            try:
                self.current_model = joblib.load(model_path)
                self.scaler = joblib.load(scaler_path)
                
                if metadata_path.exists():
                    with open(metadata_path, 'r') as f:
                        self.model_metadata = json.load(f)
                
                logger.info("✅ Modelo atual carregado")
            except Exception as e:
                logger.warning(f"⚠️ Erro ao carregar modelo: {e}")
    
    def train_model(
        self,
        X: np.ndarray,
        y: np.ndarray,
        val_split: float = 0.2,
        **kwargs
    ) -> Dict:
        """
        Treina novo modelo RandomForest
        
        Args:
            X: Features (n_samples, n_features)
            y: Labels (0=Normal, 1=Falta, 2=Pênalti)
            val_split: Proporção para validação
        
        Returns:
            Dicionário com métricas de treinamento
        """
        logger.info(f"🚀 Iniciando treinamento com {len(X)} amostras")
        
        try:
            # 1. Normalizar features
            self.scaler = StandardScaler()
            X_scaled = self.scaler.fit_transform(X)
            
            # 2. Split train/val
            from sklearn.model_selection import train_test_split
            X_train, X_val, y_train, y_val = train_test_split(
                X_scaled, y, test_size=val_split, random_state=42, stratify=y
            )
            
            # 3. Treinar modelo
            self.current_model = RandomForestClassifier(
                n_estimators=kwargs.get("n_estimators", 100),
                max_depth=kwargs.get("max_depth", 15),
                min_samples_split=kwargs.get("min_samples_split", 5),
                random_state=42,
                n_jobs=-1
            )
            
            self.current_model.fit(X_train, y_train)
            
            # 4. Avaliar
            from sklearn.metrics import accuracy_score, precision_recall_fscore_support
            
            train_acc = accuracy_score(y_train, self.current_model.predict(X_train))
            val_acc = accuracy_score(y_val, self.current_model.predict(X_val))
            
            y_pred = self.current_model.predict(X_val)
            precision, recall, f1, _ = precision_recall_fscore_support(
                y_val, y_pred, average='weighted'
            )
            
            # 5. Salvar modelo
            self._save_model(train_acc, val_acc, precision, recall, f1)
            
            metrics = {
                "train_accuracy": float(train_acc),
                "val_accuracy": float(val_acc),
                "precision": float(precision),
                "recall": float(recall),
                "f1_score": float(f1),
                "train_samples": len(X_train),
                "val_samples": len(X_val)
            }
            
            logger.info(f"✅ Modelo treinado - Val Accuracy: {val_acc:.4f}")
            
            return metrics
        
        except Exception as e:
            logger.error(f"❌ Erro no treinamento: {e}")
            raise
    
    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Faz predição com modelo atual
        
        Args:
            X: Features (n_samples, n_features)
        
        Returns:
            (predictions, probabilities)
        """
        if self.current_model is None:
            raise ValueError("Modelo não foi treinado")
        
        try:
            # Normalizar
            X_scaled = self.scaler.transform(X)
            
            # Predição
            predictions = self.current_model.predict(X_scaled)
            probabilities = self.current_model.predict_proba(X_scaled)
            
            return predictions, probabilities
        
        except Exception as e:
            logger.error(f"❌ Erro na predição: {e}")
            raise
    
    def predict_single(self, features: np.ndarray) -> Dict:
        """
        Predição para um único vídeo
        Retorna evento detectado + confiança
        """
        try:
            pred, probs = self.predict(features.reshape(1, -1))
            
            event_map = {0: "Normal", 1: "Falta", 2: "Pênalti"}
            confidence = float(probs[0][pred[0]])
            
            return {
                "event": event_map[pred[0]],
                "confidence": confidence,
                "all_probabilities": {
                    "normal": float(probs[0][0]),
                    "falta": float(probs[0][1]),
                    "penalti": float(probs[0][2]) if len(probs[0]) > 2 else 0.0
                }
            }
        
        except Exception as e:
            logger.error(f"❌ Erro na predição: {e}")
            raise
    
    def _save_model(self, train_acc, val_acc, precision, recall, f1):
        """Salva modelo e metadata"""
        try:
            # Salvar modelo
            model_path = self.model_dir / "current_model.pkl"
            joblib.dump(self.current_model, model_path)
            
            # Salvar scaler
            scaler_path = self.model_dir / "scaler.pkl"
            joblib.dump(self.scaler, scaler_path)
            
            # Salvar metadata
            self.model_metadata = {
                "version": datetime.now().isoformat(),
                "model_type": self.model_type,
                "train_accuracy": float(train_acc),
                "val_accuracy": float(val_acc),
                "precision": float(precision),
                "recall": float(recall),
                "f1_score": float(f1),
                "n_estimators": self.current_model.n_estimators,
                "max_depth": self.current_model.max_depth
            }
            
            metadata_path = self.model_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(self.model_metadata, f, indent=2)
            
            logger.info("✅ Modelo salvo com sucesso")
        
        except Exception as e:
            logger.error(f"❌ Erro ao salvar modelo: {e}")
            raise
    
    def get_model_info(self) -> Dict:
        """Retorna informações do modelo atual"""
        return {
            "loaded": self.current_model is not None,
            "metadata": self.model_metadata,
            "model_dir": str(self.model_dir)
        }
    
    def list_model_versions(self) -> List[Dict]:
        """Lista todas as versões de modelos salvos"""
        versions = []
        
        for version_file in self.model_dir.glob("version_*.pkl"):
            metadata_file = version_file.parent / version_file.name.replace(".pkl", "_meta.json")
            
            if metadata_file.exists():
                with open(metadata_file, 'r') as f:
                    meta = json.load(f)
                versions.append({
                    "filename": version_file.name,
                    "metadata": meta
                })
        
        return sorted(versions, key=lambda x: x["metadata"]["version"], reverse=True)