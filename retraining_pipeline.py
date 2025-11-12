"""
mlops/retraining_pipeline.py - Pipeline de retraining automático para modelos VAR DSS
"""

from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Optional
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

try:
    import mlflow
    import mlflow.sklearn
    from mlflow.tracking import MlflowClient
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False

# === LOGGING ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# PARTE 1: DATA VALIDATION & QUALITY CHECKS
# ============================================================================

class DataValidator:
    """Validação de qualidade dos dados de treinamento"""
    
    @staticmethod
    def check_class_balance(y: np.ndarray, threshold: float = 0.1) -> Dict:
        """Verifica desbalanceamento de classes"""
        unique, counts = np.unique(y, return_counts=True)
        proportions = counts / len(y)
        
        report = {}
        for class_label, prop in zip(unique, proportions):
            if prop < threshold:
                report[f"class_{class_label}"] = {
                    "proportion": prop,
                    "warning": f"Class {class_label} is {prop*100:.1f}% of data"
                }
        
        return report
    
    @staticmethod
    def check_data_quality(X: np.ndarray, y: np.ndarray) -> Dict:
        """Verificações gerais de qualidade"""
        report = {
            "n_samples": len(X),
            "n_features": X.shape[1] if len(X.shape) > 1 else 1,
            "n_classes": len(np.unique(y)),
            "has_nan": np.isnan(X).any(),
            "has_inf": np.isinf(X).any(),
            "feature_range": {
                "min": float(np.min(X)),
                "max": float(np.max(X)),
                "mean": float(np.mean(X)),
                "std": float(np.std(X))
            }
        }
        
        if report["has_nan"] or report["has_inf"]:
            raise ValueError("Data contains NaN or Inf values")
        
        return report


# ============================================================================
# PARTE 2: MODEL TRAINING WITH MLflow
# ============================================================================

class ModelTrainer:
    """Treina e valida modelos com MLflow tracking"""
    
    def __init__(self, experiment_name: str = "var_dss_training"):
        self.experiment_name = experiment_name
        
        if MLFLOW_AVAILABLE:
            mlflow.set_experiment(experiment_name)
            self.client = MlflowClient()
    
    def train_model(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
        hyperparams: Dict = None
    ) -> Tuple[object, Dict]:
        """Treina modelo sklearn com MLflow tracking"""
        
        if hyperparams is None:
            hyperparams = {
                "n_estimators": 100,
                "max_depth": 10,
                "min_samples_split": 5,
                "random_state": 42
            }
        
        try:
            if MLFLOW_AVAILABLE:
                with mlflow.start_run():
                    mlflow.log_params(hyperparams)
                    
                    model = RandomForestClassifier(**hyperparams)
                    model.fit(X_train, y_train)
                    
                    train_acc = model.score(X_train, y_train)
                    val_acc = model.score(X_val, y_val)
                    
                    y_pred = model.predict(X_val)
                    precision, recall, f1, _ = precision_recall_fscore_support(
                        y_val, y_pred, average='weighted'
                    )
                    
                    mlflow.log_metrics({
                        "train_accuracy": train_acc,
                        "val_accuracy": val_acc,
                        "precision": precision,
                        "recall": recall,
                        "f1_score": f1
                    })
                    
                    mlflow.sklearn.log_model(model, "model")
            else:
                model = RandomForestClassifier(**hyperparams)
                model.fit(X_train, y_train)
                
                train_acc = model.score(X_train, y_train)
                val_acc = model.score(X_val, y_val)
                
                y_pred = model.predict(X_val)
                precision, recall, f1, _ = precision_recall_fscore_support(
                    y_val, y_pred, average='weighted'
                )
            
            logger.info(f"Model trained: Val_Acc={val_acc:.4f}, F1={f1:.4f}")
            
            return model, {
                "train_accuracy": float(train_acc),
                "val_accuracy": float(val_acc),
                "precision": float(precision),
                "recall": float(recall),
                "f1": float(f1)
            }
        
        except Exception as e:
            logger.error(f"Training failed: {e}")
            raise


# ============================================================================
# PARTE 3: STANDALONE RETRAINING FUNCTION
# ============================================================================

def run_retraining_pipeline(
    data_path: str,
    model_output_dir: str = "./models",
    experiment_name: str = "var_dss_retraining"
) -> Dict:
    """
    Pipeline de retraining completo (pode ser rodado standalone)
    
    Retorna: Dictionary com métricas e localização do modelo
    """
    
    logger.info("=== VAR DSS RETRAINING PIPELINE ===")
    
    try:
        # 1. Load data
        logger.info(f"Loading data from {data_path}")
        data = np.load(data_path)
        X, y = data['X'], data['y']
        
        # 2. Validate data
        logger.info("Validating data quality...")
        validator = DataValidator()
        quality_report = validator.check_data_quality(X, y)
        balance_report = validator.check_class_balance(y)
        
        logger.info(f"Quality Report: {quality_report}")
        
        # 3. Split data
        logger.info("Splitting data into train/val/test...")
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size=0.1, random_state=42, stratify=y
        )
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=0.2, random_state=42, stratify=y_temp
        )
        
        logger.info(f"Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")
        
        # 4. Train model
        logger.info("Training model...")
        trainer = ModelTrainer(experiment_name=experiment_name)
        model, metrics = trainer.train_model(X_train, y_train, X_val, y_val)
        
        # 5. Test on hold-out set
        logger.info("Testing on hold-out set...")
        test_acc = model.score(X_test, y_test)
        metrics['test_accuracy'] = test_acc
        
        # 6. Save model
        Path(model_output_dir).mkdir(exist_ok=True)
        model_path = Path(model_output_dir) / f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
        
        logger.info(f"Model saved to {model_path}")
        
        # 7. Generate report
        report = {
            "timestamp": datetime.now().isoformat(),
            "data_path": data_path,
            "model_path": str(model_path),
            "metrics": metrics,
            "quality_report": quality_report,
            "balance_report": balance_report
        }
        
        logger.info(f"Pipeline completed! Final F1 Score: {metrics.get('f1', 0):.4f}")
        
        return report
    
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        raise


if __name__ == "__main__":
    pass