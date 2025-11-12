"""Script para baixar modelo YOLO"""
import os
from pathlib import Path
import sys

def download_yolo():
    """Baixa modelo YOLOv8"""
    
    print("📥 Baixando modelo YOLO...")
    
    try:
        from ultralytics import YOLO
        
        # Criar diretório models se não existir
        Path("models").mkdir(exist_ok=True)
        
        # Baixar modelo nano (mais rápido)
        print("⏳ Baixando yolov8n.pt...")
        model = YOLO('yolov8n.pt')
        
        print("✅ Modelo yolov8n.pt baixado com sucesso!")
        print(f"    Local: {model.model_name}")
        
        # Testar modelo
        print("\n✅ Testando modelo...")
        
        # --- CORREÇÃO AQUI ---
        # Trocamos o URL bloqueado por um URL funcional do GitHub
        results = model.predict(source='https://raw.githubusercontent.com/ultralytics/yolov5/master/data/images/bus.jpg', conf=0.25)
        # ---------------------

        print("✅ Modelo funcionando corretamente!")
        
        return True
    
    except Exception as e:
        print(f"❌ Erro ao baixar YOLO: {e}")
        return False

if __name__ == "__main__":
    success = download_yolo()
    sys.exit(0 if success else 1)