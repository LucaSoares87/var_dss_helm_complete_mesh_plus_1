#!/usr/bin/env python3
"""
VAR DSS - Machine Learning Training Pipeline
Complete end-to-end training, validation, and model registration with MLflow

Author: ML Ops Team
Date: 2025-10-19
Version: 1.0.0
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Tuple, Dict, List

import numpy as np
import pandas as pd
import yaml
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    confusion_matrix, roc_auc_score, roc_curve, auc
)

import tensorflow as tf
from tensorflow.keras import layers, Model, Sequential
from tensorflow.keras.callbacks import (
    EarlyStopping, ReduceLROnPlateau, ModelCheckpoint, TensorBoard
)
from tensorflow.keras.optimizers import Adam

import mlflow
import mlflow.keras
import matplotlib.pyplot as plt
import seaborn as sns

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataManager:
    """Manages data loading, versioning, and preprocessing"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.data_dir = Path(config.get('data_dir', './data'))
        self.feature_store_url = config.get('feature_store_url')
        
    def load_dataset(self, dataset_version: str) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Load versioned dataset from feature store"""
        logger.info(f"Loading dataset version: {dataset_version}")
        
        df = pd.read_parquet(self.data_dir / f"var_handball_dataset_{dataset_version}.parquet")
        
        # Stratified split to maintain class balance
        train, test = train_test_split(
            df, test_size=0.3, stratify=df['label'], random_state=42
        )
        val, test = train_test_split(
            test, test_size=0.5, stratify=test['label'], random_state=42
        )
        
        logger.info(f"Dataset shapes - Train: {train.shape}, Val: {val.shape}, Test: {test.shape}")
        logger.info(f"Class distribution:\n{df['label'].value_counts()}")
        
        return train, val, test
    
    def extract_features(self, df: pd.DataFrame) -> np.ndarray:
        """Extract features from raw data"""
        feature_cols = [
            'arm_velocity_m_s', 'ball_proximity_m', 'player_height_px',
            'touch_height_m', 'player_x_px', 'player_y_px',
            'ball_x_px', 'ball_y_px', 'velocity_vector_x', 'velocity_vector_y'
        ]
        
        X = df[feature_cols].values.astype(np.float32)
        X = np.nan_to_num(X, nan=0.0)
        
        return X
    
    def get_labels(self, df: pd.DataFrame) -> np.ndarray:
        """Get integer-encoded labels"""
        label_map = {
            'handball_intentional': 0,
            'handball_accidental': 1,
            'penalty_correct': 2,
            'foul': 3,
            'simulation': 4,
            'no_offense': 5
        }
        
        y = df['label'].map(label_map).values.astype(np.int32)
        return y


class ModelBuilder:
    """Constructs and compiles TensorFlow models"""
    
    @staticmethod
    def build_lstm_mlp_model(
        input_dim: int = 10,
        lstm_units: int = 256,
        dropout: float = 0.3,
        num_classes: int = 6
    ) -> Model:
        """Build LSTM + MLP classification model"""
        logger.info("Building LSTM + MLP model")
        
        model = Sequential([
            layers.Reshape((30, input_dim), input_shape=(30 * input_dim,)),
            layers.LSTM(lstm_units, return_sequences=True, dropout=dropout),
            layers.LSTM(lstm_units // 2, return_sequences=False, dropout=dropout),
            layers.Dense(256, activation='relu', kernel_regularizer='l2'),
            layers.BatchNormalization(),
            layers.Dropout(dropout),
            layers.Dense(128, activation='relu', kernel_regularizer='l2'),
            layers.BatchNormalization(),
            layers.Dropout(dropout),
            layers.Dense(64, activation='relu', kernel_regularizer='l2'),
            layers.Dropout(dropout * 0.5),
            layers.Dense(num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy', tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
        )
        
        logger.info(f"Model built. Parameters: {model.count_params():,}")
        
        return model


class TrainingPipeline:
    """Orchestrates the entire training workflow"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.data_manager = DataManager(config)
        self.model_builder = ModelBuilder()
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
    def run(self, dataset_version: str, model_type: str = 'lstm_mlp'):
        """Execute complete training pipeline"""
        
        logger.info("="*80)
        logger.info("VAR DSS Training Pipeline Started")
        logger.info("="*80)
        
        mlflow.set_experiment(f"var-dss-{model_type}")
        
        with mlflow.start_run():
            try:
                # PHASE 1: Data Loading
                logger.info("\n[PHASE 1] Data Loading...")
                train_df, val_df, test_df = self.data_manager.load_dataset(dataset_version)
                
                X_train = self.data_manager.extract_features(train_df)
                y_train = self.data_manager.get_labels(train_df)
                X_val = self.data_manager.extract_features(val_df)
                y_val = self.data_manager.get_labels(val_df)
                X_test = self.data_manager.extract_features(test_df)
                y_test = self.data_manager.get_labels(test_df)
                
                # Feature normalization
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_val_scaled = scaler.transform(X_val)
                X_test_scaled = scaler.transform(X_test)
                
                # PHASE 2: Model Building
                logger.info("\n[PHASE 2] Model Building...")
                params = {
                    'model_type': model_type,
                    'lstm_units': self.config.get('lstm_units', 256),
                    'dropout': self.config.get('dropout', 0.3),
                    'batch_size': self.config.get('batch_size', 32),
                    'epochs': self.config.get('epochs', 100),
                    'optimizer': 'adam',
                    'learning_rate': 0.001,
                    'dataset_version': dataset_version
                }
                
                mlflow.log_params(params)
                
                model = self.model_builder.build_lstm_mlp_model(
                    input_dim=X_train.shape[1],
                    lstm_units=params['lstm_units'],
                    dropout=params['dropout'],
                    num_classes=6
                )
                
                # PHASE 3: Training
                logger.info("\n[PHASE 3] Model Training...")
                callbacks = [
                    EarlyStopping(
                        monitor='val_loss',
                        patience=15,
                        restore_best_weights=True,
                        verbose=1
                    ),
                    ReduceLROnPlateau(
                        monitor='val_loss',
                        factor=0.5,
                        patience=5,
                        min_lr=1e-6,
                        verbose=1
                    ),
                    ModelCheckpoint(
                        f'./models/best_model_{self.run_id}.h5',
                        monitor='val_f1_score',
                        save_best_only=True,
                        verbose=1
                    )
                ]
                
                history = model.fit(
                    X_train_scaled, y_train,
                    validation_data=(X_val_scaled, y_val),
                    epochs=params['epochs'],
                    batch_size=params['batch_size'],
                    callbacks=callbacks,
                    class_weight='auto',
                    verbose=1
                )
                
                mlflow.log_metrics({
                    'train_loss': float(history.history['loss'][-1]),
                    'train_accuracy': float(history.history['accuracy'][-1]),
                    'val_loss': float(history.history['val_loss'][-1]),
                    'val_accuracy': float(history.history['val_accuracy'][-1])
                })
                
                # PHASE 4: Evaluation
                logger.info("\n[PHASE 4] Model Evaluation...")
                y_pred_probs = model.predict(X_test_scaled, verbose=0)
                y_pred = np.argmax(y_pred_probs, axis=1)
                
                metrics = {
                    'test_accuracy': accuracy_score(y_test, y_pred),
                    'test_f1_macro': f1_score(y_test, y_pred, average='macro', zero_division=0),
                    'test_f1_weighted': f1_score(y_test, y_pred, average='weighted', zero_division=0),
                    'test_precision': precision_score(y_test, y_pred, average='macro', zero_division=0),
                    'test_recall': recall_score(y_test, y_pred, average='macro', zero_division=0),
                    'test_roc_auc': roc_auc_score(y_test, y_pred_probs, multi_class='ovr', average='weighted')
                }
                
                mlflow.log_metrics(metrics)
                
                logger.info("\n" + "="*80)
                logger.info("EVALUATION RESULTS")
                logger.info("="*80)
                for metric_name, metric_value in metrics.items():
                    logger.info(f"{metric_name:.<50} {metric_value:.4f}")
                
                # PHASE 5: Model Registration
                logger.info("\n[PHASE 5] Model Registration...")
                model_uri = mlflow.keras.log_model(
                    model,
                    artifact_path="models",
                    signature=mlflow.models.infer_signature(X_test_scaled, y_pred_probs)
                )
                
                client = mlflow.tracking.MlflowClient()
                try:
                    client.create_registered_model(name="var-handball-detector")
                except:
                    pass
                
                model_version = client.create_model_version(
                    name="var-handball-detector",
                    source=model_uri.model_uri,
                    description=f"LSTM+MLP v{dataset_version}",
                    tags={
                        'dataset_version': dataset_version,
                        'f1_macro': str(round(metrics['test_f1_macro'], 4)),
                        'accuracy': str(round(metrics['test_accuracy'], 4)),
                        'stage': 'staging',
                        'model_type': model_type,
                        'team': 'ml-ops'
                    }
                )
                
                logger.info(f"✓ Model registered: {model_version.name} v{model_version.version}")
                
                # FINAL REPORT
                logger.info("\n" + "="*80)
                logger.info("PIPELINE COMPLETED SUCCESSFULLY")
                logger.info("="*80)
                logger.info(f"Run ID: {self.run_id}")
                logger.info(f"Dataset Version: {dataset_version}")
                logger.info(f"Test Accuracy: {metrics['test_accuracy']:.4f}")
                logger.info(f"Test F1 (Macro): {metrics['test_f1_macro']:.4f}")
                logger.info("="*80)
                
                return {
                    'status': 'success',
                    'run_id': self.run_id,
                    'metrics': metrics,
                    'model_version': model_version.version
                }
                
            except Exception as e:
                logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
                mlflow.log_param('error', str(e))
                raise


def main():
    parser = argparse.ArgumentParser(description='VAR DSS Training Pipeline')
    parser.add_argument(
        '--config', type=str, default='./ml-training/config/training-config.yaml',
        help='Path to training config file'
    )
    parser.add_argument(
        '--dataset-version', type=str, default='2025-10-19_v1.0',
        help='Dataset version to use'
    )
    parser.add_argument(
        '--model-type', type=str, default='lstm_mlp',
        choices=['lstm_mlp', '3d_cnn'],
        help='Model architecture to train'
    )
    parser.add_argument(
        '--mlflow-uri', type=str, default='http://localhost:5000',
        help='MLflow server URI'
    )
    
    args = parser.parse_args()
    
    # Load config
    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)
    
    # Configure MLflow
    mlflow.set_tracking_uri(args.mlflow_uri)
    
    # Create output directories
    Path('./models').mkdir(exist_ok=True)
    Path('./artifacts').mkdir(exist_ok=True)
    Path('./logs').mkdir(exist_ok=True)
    
    # Run pipeline
    pipeline = TrainingPipeline(config)
    result = pipeline.run(
        dataset_version=args.dataset_version,
        model_type=args.model_type
    )
    
    # Save result summary
    with open(f"./artifacts/result_{pipeline.run_id}.json", 'w') as f:
        json.dump(result, f, indent=2, default=str)
    
    print(json.dumps(result, indent=2, default=str))
    
    return 0 if result['status'] == 'success' else 1


if __name__ == '__main__':
    sys.exit(main())