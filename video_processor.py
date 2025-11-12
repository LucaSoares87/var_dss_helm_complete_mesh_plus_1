# ============================================================================
# app/video_processor.py - Processador de Vídeo (OpenCV + YOLO)
# Ferramentas gratuitas: OpenCV, YOLO (YOLOv8)
# ============================================================================

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class VideoProcessor:
    """Processa vídeos e extrai features para análise de faltas"""
    
    def __init__(self):
        self.sample_rate = int(os.getenv("VIDEO_SAMPLE_RATE", 5))
        self.resize_width = int(os.getenv("VIDEO_RESIZE_WIDTH", 640))
        self.resize_height = int(os.getenv("VIDEO_RESIZE_HEIGHT", 480))
        self.confidence_threshold = float(os.getenv("CONFIDENCE_THRESHOLD", 0.75))
        
        # Tentar carregar YOLO se disponível
        self.yolo_available = False
        try:
            from ultralytics import YOLO
            self.yolo_model = YOLO(os.getenv("YOLO_MODEL", "yolov8n.pt"))
            self.yolo_available = True
            logger.info("✅ YOLO model loaded successfully")
        except Exception as e:
            logger.warning(f"⚠️ YOLO not available: {e}")
            self.yolo_model = None
    
    def extract_frames(self, video_path: str, sample_rate: Optional[int] = None) -> List[np.ndarray]:
        """
        Extrai frames do vídeo em intervalos
        
        Args:
            video_path: Caminho do vídeo
            sample_rate: Frame rate (default: cada 5 frames)
        
        Returns:
            Lista de frames (np.ndarray)
        """
        sample_rate = sample_rate or self.sample_rate
        frames = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                raise ValueError(f"Não conseguiu abrir vídeo: {video_path}")
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            logger.info(f"Total de frames: {total_frames}")
            
            frame_count = 0
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    break
                
                # Capturar frame a cada sample_rate
                if frame_count % sample_rate == 0:
                    # Redimensionar
                    frame_resized = cv2.resize(
                        frame,
                        (self.resize_width, self.resize_height),
                        interpolation=cv2.INTER_AREA
                    )
                    frames.append(frame_resized)
                
                frame_count += 1
            
            cap.release()
            logger.info(f"✅ Extraídos {len(frames)} frames")
            
            return frames
        
        except Exception as e:
            logger.error(f"❌ Erro ao extrair frames: {e}")
            raise
    
    def extract_optical_flow(self, frames: List[np.ndarray]) -> List[np.ndarray]:
        """
        Calcula optical flow entre frames consecutivos
        Detecta movimento no vídeo
        """
        optical_flows = []
        
        if len(frames) < 2:
            return []
        
        # Converter primeiro frame para escala de cinza
        prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
        
        for frame in frames[1:]:
            curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calcular optical flow (Farneback)
            flow = cv2.calcOpticalFlowFarneback(
                prev_gray, curr_gray, None,
                pyr_scale=0.5,
                levels=3,
                winsize=15,
                iterations=3,
                poly_n=5,
                poly_sigma=1.2,
                flags=0
            )
            
            # Calcular magnitude e ângulo
            magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            
            optical_flows.append({
                "magnitude": magnitude,
                "angle": angle,
                "mean_magnitude": np.mean(magnitude),
                "max_magnitude": np.max(magnitude)
            })
            
            prev_gray = curr_gray
        
        logger.info(f"✅ Optical flow calculado para {len(optical_flows)} transições")
        return optical_flows
    
    def detect_objects_yolo(self, frames: List[np.ndarray]) -> List[Dict]:
        """
        Detecta jogadores e bola usando YOLO
        Retorna bounding boxes e confiança
        """
        if not self.yolo_available or not self.yolo_model:
            logger.warning("⚠️ YOLO não disponível, pulando detecção")
            return []
        
        detections = []
        
        try:
            for frame_idx, frame in enumerate(frames):
                # Executar YOLO
                results = self.yolo_model(frame, verbose=False)
                
                frame_detections = []
                for result in results:
                    for box in result.boxes:
                        if box.conf[0] >= self.confidence_threshold:
                            frame_detections.append({
                                "class": int(box.cls[0]),
                                "confidence": float(box.conf[0]),
                                "bbox": box.xyxy[0].cpu().numpy().tolist()
                            })
                
                detections.append({
                    "frame_idx": frame_idx,
                    "detections": frame_detections,
                    "count": len(frame_detections)
                })
            
            logger.info(f"✅ Detectados objetos em {len(detections)} frames")
            return detections
        
        except Exception as e:
            logger.error(f"❌ Erro na detecção YOLO: {e}")
            return []
    
    def extract_color_histogram(self, frames: List[np.ndarray]) -> np.ndarray:
        """
        Extrai histograma de cores (feature simples)
        Útil para detectar mudanças bruscas no vídeo
        """
        histograms = []
        
        for frame in frames:
            # Calcular histograma para cada canal BGR
            hist_b = cv2.calcHist([frame], [0], None, [256], [0, 256])
            hist_g = cv2.calcHist([frame], [1], None, [256], [0, 256])
            hist_r = cv2.calcHist([frame], [2], None, [256], [0, 256])
            
            # Normalizar
            hist_b = cv2.normalize(hist_b, hist_b).flatten()
            hist_g = cv2.normalize(hist_g, hist_g).flatten()
            hist_r = cv2.normalize(hist_r, hist_r).flatten()
            
            # Concatenar
            combined_hist = np.concatenate([hist_b, hist_g, hist_r])
            histograms.append(combined_hist)
        
        return np.array(histograms)
    
    def extract_edge_features(self, frames: List[np.ndarray]) -> np.ndarray:
        """
        Extrai bordas usando Canny edge detection
        Detecta contornos de jogadores e bola
        """
        edge_features = []
        
        for frame in frames:
            # Converter para escala de cinza
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Aplicar desfoque para reduzir ruído
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Detectar bordas
            edges = cv2.Canny(blurred, 50, 150)
            
            # Extrair features das bordas
            edge_features.append({
                "edge_density": np.sum(edges > 0) / edges.size,
                "edge_count": np.sum(edges > 0),
                "edge_mean": np.mean(edges[edges > 0]) if np.any(edges > 0) else 0
            })
        
        return edge_features
    
    def process_video_complete(self, video_path: str) -> Dict:
        """
        Pipeline completo de processamento de vídeo
        Extrai todas as features
        """
        logger.info(f"🎬 Processando vídeo: {video_path}")
        
        try:
            # 1. Extrair frames
            frames = self.extract_frames(video_path)
            
            if not frames:
                raise ValueError("Nenhum frame extraído")
            
            result = {
                "video_path": video_path,
                "total_frames_extracted": len(frames),
                "timestamp": datetime.now().isoformat(),
                "features": {}
            }
            
            # 2. Optical flow (movimento)
            optical_flows = self.extract_optical_flow(frames)
            result["features"]["optical_flow"] = {
                "mean_magnitude": np.mean([of["mean_magnitude"] for of in optical_flows]) if optical_flows else 0,
                "max_magnitude": max([of["max_magnitude"] for of in optical_flows]) if optical_flows else 0,
                "count": len(optical_flows)
            }
            
            # 3. Detecção YOLO (objetos)
            detections = self.detect_objects_yolo(frames)
            result["features"]["detections"] = {
                "total_frames_with_detections": sum(1 for d in detections if d["count"] > 0),
                "avg_objects_per_frame": np.mean([d["count"] for d in detections]) if detections else 0
            }
            
            # 4. Histograma de cores
            histograms = self.extract_color_histogram(frames)
            result["features"]["color"] = {
                "histogram_shape": histograms.shape,
                "mean_histogram": np.mean(histograms, axis=0).tolist()[:10]  # Primeiros 10 valores
            }
            
            # 5. Bordas
            edges = self.extract_edge_features(frames)
            result["features"]["edges"] = {
                "mean_edge_density": np.mean([e["edge_density"] for e in edges]),
                "max_edge_count": max([e["edge_count"] for e in edges])
            }
            
            logger.info(f"✅ Processamento completo: {len(result['features'])} features extraídas")
            
            return result
        
        except Exception as e:
            logger.error(f"❌ Erro no processamento: {e}")
            raise
    
    def get_video_metadata(self, video_path: str) -> Dict:
        """Extrai metadata do vídeo"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            metadata = {
                "path": video_path,
                "filename": Path(video_path).name,
                "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "fps": cap.get(cv2.CAP_PROP_FPS),
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "duration_seconds": int(cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS))
            }
            
            cap.release()
            return metadata
        
        except Exception as e:
            logger.error(f"❌ Erro ao extrair metadata: {e}")
            return {}