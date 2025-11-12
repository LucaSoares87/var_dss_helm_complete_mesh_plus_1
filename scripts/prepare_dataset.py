"""Script para preparar dataset"""
from pathlib import Path
import os

def prepare_dataset():
    """Cria estrutura de diretórios para dataset"""
    
    print("📁 Preparando estrutura de dataset...")
    
    # Criar diretórios
    base_dir = Path("data/labeled")
    
    folders = {
        base_dir / "normal": "Lances normais",
        base_dir / "falta": "Faltas",
        base_dir / "penalti": "Pênaltis"
    }
    
    for folder, description in folders.items():
        folder.mkdir(parents=True, exist_ok=True)
        print(f"   ✓ {folder.relative_to(Path('.'))}/ ({description})")
    
    print("\n✅ Estrutura criada com sucesso!")
    print("\n⚠️ PRÓXIMO PASSO: Adicionar vídeos às pastas:")
    print("   • data/labeled/normal/      (20+ vídeos)")
    print("   • data/labeled/falta/       (20+ vídeos)")
    print("   • data/labeled/penalti/     (15+ vídeos)")
    
    return True

if __name__ == "__main__":
    prepare_dataset()
