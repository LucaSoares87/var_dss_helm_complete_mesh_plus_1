import psycopg2
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def create_tables():
    """Cria tabelas no banco de dados"""
    
    print("🗄️ Conectando ao banco de dados...")
    
    try:
        # Conectar
        conn = psycopg2.connect(
            os.getenv("DATABASE_URL") or 
            "postgresql://var_user:var_password@localhost:5432/var_dss_db"
        )
        
        cur = conn.cursor()
        
        print("📝 Lendo schema.sql...")
        
        # Ler arquivo SQL
        with open("database_schema.sql", "r", encoding="utf-8") as f:
            schema_sql = f.read()
        
        # Executar
        print("⚙️ Executando queries...")
        cur.execute(schema_sql)
        
        # Commit
        conn.commit()
        
        print("✅ Tabelas criadas com sucesso!")
        
        # Listar tabelas
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema='public'
        """)
        
        tables = cur.fetchall()
        print(f"\n📊 Tabelas criadas ({len(tables)}):")
        for table in tables:
            print(f"   • {table[0]}")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False
    
    return True

if __name__ == "__main__":
    create_tables()
