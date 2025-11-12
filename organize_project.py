# ============================================================================
# organize_project.py v2.0 - Organizador de Projeto VAR DSS
# Agora cria pastas automaticamente! 
# Executar: python organize_project.py
# ============================================================================

"""
Script inteligente que organiza arquivos do projeto VAR DSS
e cria TODAS as pastas necessárias automaticamente.

Uso:
  python organize_project.py                    # Executar completo
  python organize_project.py --check            # Apenas verificar
  python organize_project.py --init             # Apenas criar pastas
  python organize_project.py --dry-run          # Simular sem fazer
  python organize_project.py --rollback         # Reverter última ação
  python organize_project.py --validate         # Validar estrutura
  python organize_project.py --help             # Mostrar ajuda
"""

import os
import sys
import shutil
import json
import logging
from pathlib import Path
from typing import Dict, List, Set, Tuple
from datetime import datetime
import argparse

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# MAPA COMPLETO DE ESTRUTURA DO PROJETO
# ============================================================================

# Mapa de arquivos para suas pastas destino
FILE_MAPPING = {
    # === RAIZ (OK - devem ficar aqui) ===
    'Dockerfile': '.',
    'docker-compose.yml': '.',
    '.env.example': '.',
    'requirements.txt': '.',
    'pytest.ini': '.',
    'setup_complete.ps1': '.',
    'build.ps1': '.',
    '.gitignore': '.',
    'README.md': '.',
    'Makefile': '.',
    'database_schema.sql': '.',
    'frontend_app.py': '.',
    'organize_project.py': '.',
    
    # === APP ===
    'app/main.py': 'app',
    'app/__init__.py': 'app',
    'app/video_processor.py': 'app',
    'app/models_manager.py': 'app',
    'app/schemas.py': 'app',
    'app/utils.py': 'app',
    
    # === CONFIG ===
    'config/settings.py': 'config',
    'config/logging.py': 'config',
    'config/__init__.py': 'config',
    
    # === MODELS ===
    'models/__init__.py': 'models',
    'models/current_model.pkl': 'models',
    'models/metadata.json': 'models',
    
    # === TESTS ===
    'tests/__init__.py': 'tests',
    'tests/test_api.py': 'tests',
    'tests/conftest.py': 'tests',
    'tests/unit/__init__.py': 'tests/unit',
    'tests/integration/__init__.py': 'tests/integration',
    'tests/e2e/__init__.py': 'tests/e2e',
    
    # === MLOPS ===
    'mlops/__init__.py': 'mlops',
    'mlops/retraining_pipeline.py': 'mlops',
    'mlops/feature_engineering.py': 'mlops',
    'mlops/configs/__init__.py': 'mlops/configs',
    'mlops/configs/mlflow_config.yaml': 'mlops/configs',
    'mlops/configs/airflow_config.yaml': 'mlops/configs',
    'mlops/configs/training_config.yaml': 'mlops/configs',
    'mlops/models/__init__.py': 'mlops/models',
    
    # === SCRIPTS ===
    'scripts/__init__.py': 'scripts',
    'scripts/download_model_yolo.py': 'scripts',
    'scripts/prepare_dataset.py': 'scripts',
    'scripts/train_model.py': 'scripts',
    'scripts/docker/__init__.py': 'scripts/docker',
    'scripts/docker/build.sh': 'scripts/docker',
    'scripts/docker/push.sh': 'scripts/docker',
    'scripts/docker/clean.sh': 'scripts/docker',
    'scripts/k8s/__init__.py': 'scripts/k8s',
    'scripts/k8s/deploy.sh': 'scripts/k8s',
    'scripts/k8s/logs.sh': 'scripts/k8s',
    'scripts/k8s/cleanup.sh': 'scripts/k8s',
    
    # === GITHUB ===
    '.github/workflows/ci-cd.yml': '.github/workflows',
    
    # === HELM ===
    'charts/var-dss/Chart.yaml': 'charts/var-dss',
    'charts/var-dss/values.yaml': 'charts/var-dss',
    'charts/var-dss/values-dev.yaml': 'charts/var-dss',
    'charts/var-dss/values-staging.yaml': 'charts/var-dss',
    'charts/var-dss/values-production.yaml': 'charts/var-dss',
    'charts/var-dss/templates/deployment.yaml': 'charts/var-dss/templates',
    'charts/var-dss/templates/service.yaml': 'charts/var-dss/templates',
    'charts/var-dss/templates/configmap.yaml': 'charts/var-dss/templates',
    'charts/var-dss/dashboards/var_api_red.json': 'charts/var-dss/dashboards',
    
    # === DOCS ===
    'docs/README.md': 'docs',
    'docs/00_ANALISE_MATURIDADE_PROJETO.md': 'docs',
    'docs/07_RESOLVENDO_InvalidImageName.md': 'docs',
    'docs/09_DASHBOARD_EXECUTIVO.md': 'docs',
    'docs/10_INDICE_MESTRE.md': 'docs',
    'docs/11_SUMARIO_EXECUTIVO.md': 'docs',
    'docs/MVP_PLAN.md': 'docs',
    'docs/SETUP_GRATUITO.md': 'docs',
    'docs/DATASET_GUIDE.md': 'docs',
    'docs/CBF_PROPOSAL.md': 'docs',
    
    # === DATA ===
    'data/raw/.gitkeep': 'data/raw',
    'data/labeled/.gitkeep': 'data/labeled',
    'data/processed/.gitkeep': 'data/processed',
}

# Arquivos que podem ficar na raiz temporariamente
ALLOWED_IN_ROOT = {
    'Dockerfile', 'docker-compose.yml', '.env.example', 'requirements.txt',
    'pytest.ini', 'setup_complete.ps1', 'build.ps1', '.gitignore',
    'README.md', 'Makefile', 'database_schema.sql', 'frontend_app.py',
    'organize_project.py', '.history', '.git', '.venv', '__pycache__',
    '.organize_history.json', 'poetry.lock', 'Pipfile.lock',
}

# Diretórios que nunca devem ser movidos
PROTECTED_DIRS = {'.git', '.venv', '__pycache__', '.pytest_cache', '.idea', '.vscode', 'node_modules'}

# Histórico de operações
HISTORY_FILE = Path('.organize_history.json')

# ============================================================================
# CLASSE PRINCIPAL
# ============================================================================

class ProjectOrganizer:
    """Organiza arquivos e cria pastas do projeto VAR DSS"""
    
    def __init__(self, root_dir: str = '.'):
        self.root_dir = Path(root_dir).resolve()
        self.operations = []
        self.errors = []
        self.skipped = []
        self.folders_created = set()
        self.folders_needed = self._extract_folders()
    
    def _extract_folders(self) -> Set[Path]:
        """Extrai todas as pastas necessárias do FILE_MAPPING"""
        folders = set()
        
        for filepath in FILE_MAPPING.keys():
            dest_folder = FILE_MAPPING[filepath]
            if dest_folder != '.':
                folders.add(Path(dest_folder))
        
        # Adicionar subpastas
        folders_list = list(folders)
        for folder in folders_list:
            # Adicionar pastas pai
            for parent in folder.parents:
                if parent != Path('.'):
                    folders.add(parent)
        
        return folders
    
    def check_structure(self) -> Tuple[List[str], List[str], List[str]]:
        """
        Verifica estrutura atual do projeto
        Retorna: (arquivos_na_raiz_deslocados, arquivos_ok, arquivos_faltando)
        """
        
        logger.info("🔍 Verificando estrutura do projeto...")
        
        misplaced = []
        ok = []
        missing = []
        
        # Verificar arquivos que devem estar em outras pastas
        for filename in os.listdir(self.root_dir):
            filepath = self.root_dir / filename
            
            # Ignorar diretórios protegidos
            if filepath.is_dir():
                if filename in PROTECTED_DIRS:
                    continue
                continue
            
            # Ignorar arquivos especiais
            if filename.startswith('.') and filename not in {'.env.example', '.gitignore'}:
                continue
            
            # Se está na raiz e não deveria estar
            if filename in FILE_MAPPING and FILE_MAPPING[filename] != '.':
                misplaced.append(filename)
            elif filename in ALLOWED_IN_ROOT:
                ok.append(filename)
        
        # Verificar arquivos que faltam (apenas os importantes)
        important_files = {
            'Dockerfile', 'docker-compose.yml', 'requirements.txt',
            'app/main.py', 'app/__init__.py', 'database_schema.sql'
        }
        
        for original_path in important_files:
            full_path = self.root_dir / original_path
            if not full_path.exists():
                missing.append(original_path)
        
        return misplaced, ok, missing
    
    def print_check_report(self, misplaced: List[str], ok: List[str], missing: List[str]):
        """Imprime relatório de verificação"""
        
        print("\n" + "="*70)
        print("📊 RELATÓRIO DE ESTRUTURA DO PROJETO VAR DSS")
        print("="*70)
        
        print(f"\n✅ Arquivos OK (na raiz): {len(ok)}")
        for f in sorted(ok)[:8]:
            print(f"   • {f}")
        if len(ok) > 8:
            print(f"   ... e mais {len(ok)-8}")
        
        print(f"\n❌ Arquivos Deslocados (raiz → pastas): {len(misplaced)}")
        for f in sorted(misplaced):
            dest = FILE_MAPPING.get(f, '?')
            print(f"   • {f} → {dest}/")
        
        print(f"\n📁 Pastas Necessárias: {len(self.folders_needed)}")
        for folder in sorted(self.folders_needed)[:8]:
            exists = "✓" if (self.root_dir / folder).exists() else "✗"
            print(f"   {exists} {folder}/")
        if len(self.folders_needed) > 8:
            print(f"   ... e mais {len(self.folders_needed)-8}")
        
        if missing:
            print(f"\n⚠️ Arquivos Importantes Faltando: {len(missing)}")
            for f in missing:
                print(f"   • {f}")
        
        print("\n" + "="*70)
    
    def create_folders(self, create_init: bool = True, dry_run: bool = False) -> int:
        """
        Cria todas as pastas necessárias
        
        Args:
            create_init: Se True, cria __init__.py em pastas Python
            dry_run: Se True, apenas simula sem fazer
        
        Returns:
            Número de pastas criadas
        """
        
        logger.info(f"📁 Criando pastas necessárias {'(DRY RUN)' if dry_run else ''}...")
        
        count = 0
        
        for folder in sorted(self.folders_needed):
            folder_path = self.root_dir / folder
            
            if folder_path.exists():
                logger.debug(f"   ✓ (já existe) {folder}/")
                continue
            
            try:
                if dry_run:
                    logger.info(f"   [DRY RUN] Criar: {folder}/")
                else:
                    folder_path.mkdir(parents=True, exist_ok=True)
                    logger.info(f"   ✓ {folder}/")
                    self.folders_created.add(folder_path)
                
                count += 1
                
                # Criar __init__.py em pastas Python
                if create_init and not dry_run:
                    # Apenas em pastas Python (app, config, mlops, etc)
                    python_folders = {'app', 'config', 'mlops', 'tests', 'scripts'}
                    
                    folder_name = folder.parts[0] if folder.parts else ''
                    if folder_name in python_folders:
                        init_file = folder_path / '__init__.py'
                        if not init_file.exists():
                            init_file.touch()
                            logger.debug(f"      └─ __init__.py")
                
                # Criar .gitkeep em pastas de dados
                if not dry_run:
                    if 'data' in str(folder):
                        gitkeep = folder_path / '.gitkeep'
                        if not gitkeep.exists():
                            gitkeep.touch()
                            logger.debug(f"      └─ .gitkeep")
            
            except Exception as e:
                logger.error(f"   ✗ Erro ao criar {folder}: {e}")
                self.errors.append({'folder': str(folder), 'error': str(e)})
                return -1
        
        logger.info(f"✅ {count} pasta(s) criada(s)")
        return count
    
    def organize(self, dry_run: bool = False) -> bool:
        """
        Organiza arquivos para suas pastas corretas
        
        Args:
            dry_run: Se True, apenas simula sem fazer
        
        Returns:
            True se sucesso, False se falha
        """
        
        logger.info(f"🚀 Movendo arquivos {'(DRY RUN)' if dry_run else ''}...")
        
        misplaced, ok, missing = self.check_structure()
        
        if not misplaced:
            logger.info("✅ Nenhum arquivo para mover!")
            return True
        
        logger.info(f"📦 {len(misplaced)} arquivo(s) para mover")
        
        for filename in sorted(misplaced):
            try:
                src = self.root_dir / filename
                dest_folder = self.root_dir / FILE_MAPPING[filename]
                dest_file = dest_folder / filename
                
                # Garantir que a pasta existe
                if not dry_run:
                    dest_folder.mkdir(parents=True, exist_ok=True)
                
                # Verificar conflito
                if dest_file.exists() and dest_file != src:
                    logger.warning(f"⚠️ Arquivo já existe: {dest_file}")
                    self.skipped.append(filename)
                    continue
                
                # Mover arquivo
                if dry_run:
                    logger.info(f"   [DRY RUN] Mover: {src.name} → {FILE_MAPPING[filename]}/")
                else:
                    shutil.move(str(src), str(dest_file))
                    logger.info(f"   ✓ {filename} → {FILE_MAPPING[filename]}/")
                
                self.operations.append({
                    'action': 'move',
                    'from': str(src.relative_to(self.root_dir)),
                    'to': str(dest_file.relative_to(self.root_dir)),
                    'timestamp': datetime.now().isoformat()
                })
            
            except Exception as e:
                logger.error(f"   ✗ Erro ao mover {filename}: {e}")
                self.errors.append({'file': filename, 'error': str(e)})
                return False
        
        # Salvar histórico
        if not dry_run and self.operations:
            self._save_history()
        
        return True
    
    def full_organize(self, dry_run: bool = False) -> bool:
        """Executa organização completa (criar + mover)"""
        
        # Passo 1: Criar pastas
        if self.create_folders(create_init=True, dry_run=dry_run) < 0:
            return False
        
        # Passo 2: Mover arquivos
        if not self.organize(dry_run=dry_run):
            return False
        
        return True
    
    def _save_history(self):
        """Salva histórico de operações"""
        
        history = []
        
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, 'r') as f:
                    history = json.load(f)
            except:
                history = []
        
        history.append({
            'timestamp': datetime.now().isoformat(),
            'operations': self.operations,
            'errors': self.errors,
            'skipped': self.skipped,
            'folders_created': [str(f) for f in self.folders_created]
        })
        
        with open(HISTORY_FILE, 'w') as f:
            json.dump(history, f, indent=2)
        
        logger.info(f"📝 Histórico salvo em {HISTORY_FILE}")
    
    def rollback(self) -> bool:
        """Desfaz última operação (rollback)"""
        
        if not HISTORY_FILE.exists():
            logger.error("❌ Nenhum histórico encontrado")
            return False
        
        try:
            with open(HISTORY_FILE, 'r') as f:
                history = json.load(f)
        except:
            logger.error("❌ Erro ao ler histórico")
            return False
        
        if not history:
            logger.error("❌ Histórico vazio")
            return False
        
        last_operation = history[-1]
        logger.info(f"🔄 Desfazendo operações de {last_operation['timestamp']}...")
        
        # Reverter movimentos na ordem inversa
        for op in reversed(last_operation['operations']):
            if op['action'] == 'move':
                try:
                    src = self.root_dir / op['to']
                    dst = self.root_dir / op['from']
                    
                    if src.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src), str(dst))
                        logger.info(f"   ↩️ {src.name} → {dst}")
                except Exception as e:
                    logger.error(f"   ✗ Erro no rollback: {e}")
                    return False
        
        # Remover última entrada do histórico
        history.pop()
        with open(HISTORY_FILE, 'w') as f:
            json.dump(history, f, indent=2)
        
        logger.info("✅ Rollback concluído!")
        return True
    
    def validate(self) -> bool:
        """Valida se projeto está organizado corretamente"""
        
        logger.info("✓ Validando estrutura do projeto...")
        
        issues = 0
        
        # Verificar se todas as pastas existem
        for folder in sorted(self.folders_needed):
            folder_path = self.root_dir / folder
            if not folder_path.exists():
                logger.warning(f"⚠️ Pasta faltando: {folder}/")
                issues += 1
        
        # Verificar arquivos importantes
        important_files = {
            'Dockerfile': 'API container',
            'requirements.txt': 'Python dependencies',
            'app/main.py': 'FastAPI application',
            'database_schema.sql': 'Database initialization',
        }
        
        for file, desc in important_files.items():
            file_path = self.root_dir / file
            if not file_path.exists():
                logger.warning(f"⚠️ Arquivo importante faltando: {file} ({desc})")
                issues += 1
        
        if issues == 0:
            logger.info("✅ Validação OK - Projeto bem organizado!")
            return True
        else:
            logger.warning(f"⚠️ {issues} problema(s) encontrado(s)")
            return False
    
    def print_summary(self):
        """Imprime resumo final"""
        
        print("\n" + "="*70)
        print("📊 RESUMO DA OPERAÇÃO")
        print("="*70)
        
        print(f"\n✅ Pastas Criadas: {len(self.folders_created)}")
        if self.folders_created:
            for folder in sorted(self.folders_created)[:5]:
                print(f"   • {folder.relative_to(self.root_dir)}/")
            if len(self.folders_created) > 5:
                print(f"   ... e mais {len(self.folders_created)-5}")
        
        print(f"\n✅ Arquivos Movidos: {len(self.operations)}")
        if self.operations:
            for op in self.operations[:5]:
                print(f"   • {op['from']} → {op['to']}")
            if len(self.operations) > 5:
                print(f"   ... e mais {len(self.operations)-5}")
        
        print(f"\n❌ Erros: {len(self.errors)}")
        if self.errors:
            for err in self.errors:
                print(f"   • {err}")
        
        print(f"\n⏭️ Ignorados: {len(self.skipped)}")
        if self.skipped:
            for skip in self.skipped:
                print(f"   • {skip}")
        
        print("\n" + "="*70)

# ============================================================================
# FUNÇÕES DE CLI
# ============================================================================

def main():
    """Função principal"""
    
    parser = argparse.ArgumentParser(
        description='Organizador de Projeto VAR DSS v2.0',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Exemplos de uso:

  1. Verificar estrutura (sem fazer nada):
     python organize_project.py --check

  2. Criar apenas as pastas necessárias:
     python organize_project.py --init

  3. Simular organização (ver o que vai ser feito):
     python organize_project.py --dry-run

  4. Executar organização completa (RECOMENDADO):
     python organize_project.py

  5. Validar se está tudo ok:
     python organize_project.py --validate

  6. Desfazer última organização:
     python organize_project.py --rollback

Fluxo recomendado:
  1. python organize_project.py --check      (verificar)
  2. python organize_project.py --dry-run    (simular)
  3. python organize_project.py              (executar)
  4. python organize_project.py --validate   (validar)
        '''
    )
    
    parser.add_argument('--check', action='store_true',
                       help='Apenas verificar estrutura (não faz nada)')
    parser.add_argument('--init', action='store_true',
                       help='Apenas criar pastas (não move arquivos)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Simular organização sem fazer')
    parser.add_argument('--rollback', action='store_true',
                       help='Desfazer última organização')
    parser.add_argument('--validate', action='store_true',
                       help='Validar se projeto está bem organizado')
    parser.add_argument('--dir', default='.', type=str,
                       help='Diretório raiz do projeto (default: .)')
    parser.add_argument('--verbose', action='store_true',
                       help='Modo verbose (mais detalhes)')
    
    args = parser.parse_args()
    
    # Aumentar log level se verbose
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Criar organizador
    organizer = ProjectOrganizer(args.dir)
    
    # MODO: Check (apenas verificar)
    if args.check:
        print("\n" + "="*70)
        print("🔍 MODO VERIFICAÇÃO")
        print("="*70)
        
        misplaced, ok, missing = organizer.check_structure()
        organizer.print_check_report(misplaced, ok, missing)
        
        print("\n💡 Dica: Execute 'python organize_project.py' para organizar")
        
        return 0
    
    # MODO: Init (apenas criar pastas)
    if args.init:
        print("\n" + "="*70)
        print("📁 MODO INICIALIZAÇÃO (Apenas criar pastas)")
        print("="*70)
        
        if organizer.create_folders(create_init=True, dry_run=False) >= 0:
            print("\n✅ Pastas criadas com sucesso!")
            print("💡 Execute 'python organize_project.py' para mover arquivos")
            return 0
        else:
            print("\n❌ Erro ao criar pastas")
            return 1
    
    # MODO: Rollback (desfazer)
    if args.rollback:
        print("\n" + "="*70)
        print("🔄 MODO ROLLBACK")
        print("="*70)
        
        if organizer.rollback():
            return 0
        else:
            return 1
    
    # MODO: Validate (validar)
    if args.validate:
        print("\n" + "="*70)
        print("✓ MODO VALIDAÇÃO")
        print("="*70)
        
        if organizer.validate():
            print("\n✅ Projeto está bem organizado!")
            return 0
        else:
            print("\n⚠️ Projeto tem problemas")
            return 1
    
    # MODO: Normal (organização completa)
    print("\n" + "="*70)
    print(f"🚀 MODO {'DRY-RUN' if args.dry_run else 'ORGANIZAÇÃO COMPLETA'}")
    print("="*70)
    
    # Verificar
    misplaced, ok, missing = organizer.check_structure()
    
    if not misplaced and not organizer.folders_needed:
        print("\n✅ Projeto já está organizado!")
        return 0
    
    # Mostrar o que vai ser feito
    print(f"\n📦 Pastas a criar: {len(organizer.folders_needed)}")
    print(f"📦 Arquivos a mover: {len(misplaced)}")
    
    if not args.dry_run:
        # Pedir confirmação
        print("\n❓ Deseja continuar? (s/n): ", end='')
        response = input().strip().lower()
        
        if response != 's':
            print("❌ Operação cancelada")
            return 1
    
    # Executar organização
    if not organizer.full_organize(dry_run=args.dry_run):
        print("\n❌ Erro durante organização")
        organizer.print_summary()
        return 1
    
    # Validar
    organizer.validate()
    
    # Resumo
    organizer.print_summary()
    
    if not args.dry_run:
        print("\n✅ PROJETO ORGANIZADO COM SUCESSO!")
        print(f"📝 Histórico: {HISTORY_FILE}")
        print("💡 Execute 'python organize_project.py --validate' para confirmar")
    else:
        print("\n✅ SIMULAÇÃO CONCLUÍDA (nenhum arquivo foi movido)")
        print("💡 Execute 'python organize_project.py' para executar de verdade")
    
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️ Operação cancelada pelo usuário")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Erro fatal: {e}")
        sys.exit(1)