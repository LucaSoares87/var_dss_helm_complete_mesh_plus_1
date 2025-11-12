"""
Script para aumentar o dataset de vídeos aplicando transformações
para criar mais dados de treinamento (data augmentation).
"""
import os
import cv2
import numpy as np
from pathlib import Path
import logging

# Configuração do logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Configurações Principais ---
BASE_DATA_DIR = Path("data/labeled")
CATEGORIES = ["falta", "penalti", "normal"]
TARGET_COUNT = 10  # Quantas novas versões criar por vídeo
# --------------------------------

def augment_video(video_path: Path, output_dir: Path, video_index: int):
    """
    Aplica 3 transformações em um vídeo e salva as novas versões.
    """
    if not video_path.exists():
        logger.warning(f"Vídeo original não encontrado: {video_path}")
        return 0
    
    # 1. Rotação Leve (ex: -5 graus)
    # 2. Zoom In (ex: 110%)
    # 3. Alteração de Brilho (ex: +20)
    augmentations = {
        "rot": -5,
        "zoom": 1.1,
        "bright": 20
    }
    
    count = 0
    for aug_name, value in augmentations.items():
        output_filename = output_dir / f"{video_path.stem}_aug_{aug_name}_{video_index}.mp4"
        
        # Pular se o arquivo já existir
        if output_filename.exists():
            logger.info(f"Arquivo já existe, pulando: {output_filename.name}")
            continue

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            logger.error(f"Não foi possível abrir o vídeo: {video_path}")
            continue
            
        # Obter propriedades do vídeo original
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        out = cv2.VideoWriter(str(output_filename), fourcc, fps, (width, height))
        
        logger.info(f"Processando [{aug_name}]: {output_filename.name}...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            try:
                # Aplicar a transformação
                if aug_name == "rot":
                    M = cv2.getRotationMatrix2D((width / 2, height / 2), value, 1)
                    augmented_frame = cv2.warpAffine(frame, M, (width, height))
                
                elif aug_name == "zoom":
                    new_h, new_w = int(height * value), int(width * value)
                    center_h, center_w = height // 2, width // 2
                    
                    # Recortar o centro do frame aumentado
                    zoomed = cv2.resize(frame, (new_w, new_h))
                    start_h = (new_h - height) // 2
                    start_w = (new_w - width) // 2
                    augmented_frame = zoomed[start_h:start_h + height, start_w:start_w + width]
                
                elif aug_name == "bright":
                    # Adiciona brilho (cuidado para não estourar 255)
                    augmented_frame = np.clip(frame.astype(np.int16) + value, 0, 255).astype(np.uint8)
                
                out.write(augmented_frame)
            
            except Exception as e:
                logger.error(f"Falha ao aplicar transformação '{aug_name}' no frame: {e}")
                # Escreve o frame original em caso de erro para não corromper o vídeo
                out.write(frame)

        cap.release()
        out.release()
        count += 1
        
    cv2.destroyAllWindows()
    return count


def main():
    logger.info("Iniciando script de Augmentation...")
    logger.info(f"Procurando vídeos em: {BASE_DATA_DIR}")
    
    original_videos = []
    for category in CATEGORIES:
        category_dir = BASE_DATA_DIR / category
        if not category_dir.exists():
            logger.warning(f"Diretório da categoria não encontrado: {category_dir}")
            continue
            
        # Encontra apenas os vídeos originais (que não contêm '_aug_')
        for video_file in category_dir.glob("*.mp4"):
            if "_aug_" not in video_file.name:
                original_videos.append(video_file)
                
    if not original_videos:
        logger.error("Nenhum vídeo original encontrado. Faça o download dos vídeos primeiro.")
        return

    logger.info(f"{len(original_videos)} vídeos originais encontrados.")
    total_created = 0
    
    # Criar um número alvo de vídeos
    # Se temos 4 vídeos e queremos 10 de cada, precisamos de 2.5 "rodadas"
    # (O script faz 3 por rodada, então faremos 3-4 rodadas)
    rounds = (TARGET_COUNT // 3) + 1
    
    for i in range(rounds):
        logger.info(f"--- Rodada de Augmentation {i+1} / {rounds} ---")
        for video_path in original_videos:
            output_dir = video_path.parent
            created = augment_video(video_path, output_dir, video_index=i+1)
            total_created += created

    logger.info("=============================================")
    logger.info("✅ Augmentation Concluído!")
    logger.info(f"Total de novos vídeos criados: {total_created}")
    logger.info("=============================================")


if __name__ == "__main__":
    main()