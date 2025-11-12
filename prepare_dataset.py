# ============================================================================
# scripts/prepare_dataset.py - Preparar dataset para treinamento
# Organiza vídeos em estrutura padrão
# ============================================================================

"""
Script para organizar dataset
Estrutura esperada:
  data/labeled/
  ├── normal/
  │   ├── video1.mp4
  │   ├── video2.mp4
  │   └── ...
  ├── falta/
  │   ├── video1.mp4
  │   └── ...
  └── penalti/
      ├── video1.mp4
      └── ...

Executar: python scripts/prepare_dataset.py
"""

import os
import shutil
import json
import logging
from pathlib import Path
from typing import Dict, List
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatasetPreparer:
    """Prepara dataset para treinamento"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.labeled_dir = self.data_dir / "labeled"
        self.raw_dir = self.data_dir / "raw"
        
        # Classes
        self.classes = {
            "normal": 0,
            "falta": 1,
            "penalti": 2
        }
    
    def create_directory_structure(self):
        """Cria estrutura de diretórios"""
        logger.info("📁 Criando estrutura de diretórios...")
        
        self.labeled_dir.mkdir(parents=True, exist_ok=True)
        
        for class_name in self.classes.keys():
            class_dir = self.labeled_dir / class_name
            class_dir.mkdir(exist_ok=True)
            logger.info(f"   ✓ {class_dir}")
        
        logger.info("✅ Estrutura criada!")
    
    def list_videos(self) -> Dict[str, List[Path]]:
        """Lista todos os vídeos por classe"""
        videos = {}
        
        for class_name in self.classes.keys():
            class_dir = self.labeled_dir / class_name
            video_files = list(class_dir.glob("*.mp4"))
            video_files.extend(class_dir.glob("*.mov"))
            video_files.extend(class_dir.glob("*.avi"))
            
            videos[class_name] = video_files
            logger.info(f"   {class_name}: {len(video_files)} vídeos")
        
        return videos
    
    def create_metadata(self):
        """Cria arquivo de metadata do dataset"""
        logger.info("📝 Criando metadata...")
        
        videos = self.list_videos()
        
        metadata = {
            "created_at": __import__('datetime').datetime.now().isoformat(),
            "total_videos": sum(len(v) for v in videos.values()),
            "classes": self.classes,
            "distribution": {class_name: len(videos[class_name]) for class_name in self.classes},
            "videos": {}
        }
        
        # Listar todos os vídeos
        for class_name, video_list in videos.items():
            for video_path in video_list:
                metadata["videos"][str(video_path)] = {
                    "class": class_name,
                    "class_id": self.classes[class_name],
                    "filename": video_path.name
                }
        
        # Salvar
        metadata_file = self.labeled_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"✅ Metadata salva em {metadata_file}")
        
        return metadata
    
    def validate_dataset(self) -> bool:
        """Valida se dataset está OK"""
        logger.info("🔍 Validando dataset...")
        
        videos = self.list_videos()
        
        total = sum(len(v) for v in videos.values())
        
        if total == 0:
            logger.warning("⚠️ Nenhum vídeo encontrado!")
            return False
        
        # Verificar balance
        for class_name, video_list in videos.items():
            if len(video_list) == 0:
                logger.warning(f"⚠️ Classe '{class_name}' vazia!")
        
        logger.info(f"✅ Dataset validado: {total} vídeos")
        return True
    
    def generate_summary(self) -> str:
        """Gera resumo do dataset"""
        logger.info("📊 Gerando resumo...")
        
        metadata = self.create_metadata()
        
        summary = f"""
===========================================
RESUMO DO DATASET
===========================================

Total de vídeos: {metadata['total_videos']}

Distribuição:
"""
        for class_name, count in metadata['distribution'].items():
            percentage = (count / metadata['total_videos'] * 100) if metadata['total_videos'] > 0 else 0
            summary += f"  {class_name:10s}: {count:3d} vídeos ({percentage:5.1f}%)\n"
        
        summary += f"""
Localização: {self.labeled_dir}

Próximos passos:
  1. Verifique se está balanceado
  2. Execute: python scripts/extract_features.py
  3. Execute: python scripts/train_model.py

===========================================
"""
        
        logger.info(summary)
        return summary

def main():
    """Executa preparação do dataset"""
    
    preparer = DatasetPreparer()
    
    # Criar estrutura
    preparer.create_directory_structure()
    
    # Validar
    if preparer.validate_dataset():
        # Gerar summary
        preparer.generate_summary()
        logger.info("✅ Dataset pronto!")
    else:
        logger.warning("⚠️ Dataset vazio. Adicione vídeos em:")
        logger.info(f"   {preparer.labeled_dir}")

if __name__ == "__main__":
    main()