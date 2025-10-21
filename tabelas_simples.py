import pandas as pd
import sqlite3
import os

# CONFIGURAÇÃO
CSV_FILE = "sympla_export.csv"
DB_FILE = "sympla_simple.db"
EXPORT_DIR = "tabelas_simples"

os.makedirs(EXPORT_DIR, exist_ok=True)

def create_simple_schema(conn):

    schema = """
    -- EVENTOS (básico)
    CREATE TABLE IF NOT EXISTS eventos (
        id_evento INTEGER PRIMARY KEY,
        nome_evento TEXT,
        data_evento TEXT,
        cidade_evento TEXT,
        estado_evento TEXT
    );

    -- PARTICIPANTES (básico)  
    CREATE TABLE IF NOT EXISTS participantes (
        id_participante INTEGER PRIMARY KEY,
        nome TEXT,
        sobrenome TEXT,
        email TEXT
    );

    -- PARTICIPANTES ÚNICOS (simples)
    CREATE TABLE IF NOT EXISTS participantes_unicos (
        id_unico INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        nome TEXT,
        sobrenome TEXT,
        total_ingressos INTEGER DEFAULT 0
    );

    -- INGRESSOS (liga eventos e participantes)
    CREATE TABLE IF NOT EXISTS ingressos (
        ticket_number TEXT PRIMARY KEY,
        id_evento INTEGER,
        id_participante INTEGER,
        id_unico INTEGER,
        tipo_ingresso TEXT,
        FOREIGN KEY (id_evento) REFERENCES eventos(id_evento),
        FOREIGN KEY (id_participante) REFERENCES participantes(id_participante),
        FOREIGN KEY (id_unico) REFERENCES participantes_unicos(id_unico)
    );
    """
    conn.executescript(schema)

def encontrar_participantes_unicos(df):
    """Encontra participantes únicos baseado no email - SIMPLES"""
    print("🔍 Identificando participantes únicos...")
    
    # Agrupar por email (forma mais simples)
    participantes_agrupados = df.groupby('email').agg({
        'id_participante_sympla': 'first',
        'nome': 'first', 
        'sobrenome': 'first',
        'ticket_number': 'count'
    }).reset_index()
    
    participantes_agrupados = participantes_agrupados.rename(columns={
        'id_participante_sympla': 'id_original',
        'ticket_number': 'total_ingressos'
    })
    
    # Adicionar ID único
    participantes_agrupados['id_unico'] = range(1, len(participantes_agrupados) + 1)
    
    print(f"✅ {len(participantes_agrupados)} participantes únicos identificados")
    print(f"📊 Redução de {len(df)} para {len(participantes_agrupados)} registros")
    
    return participantes_agrupados

def importar_dados_simples():

    print("📥 Importando dados...")
    

    df = pd.read_csv(CSV_FILE)
    

    participantes_unicos_df = encontrar_participantes_unicos(df)
    

    email_para_unico = dict(zip(participantes_unicos_df['email'], participantes_unicos_df['id_unico']))

    conn = sqlite3.connect(DB_FILE)
    create_simple_schema(conn)
    
    # 1. EVENTOS
    eventos = df[['id_evento', 'nome_evento', 'data_evento', 'cidade_evento', 'estado_evento']].drop_duplicates()
    eventos.to_sql('eventos', conn, if_exists='replace', index=False)
    print(f"✅ {len(eventos)} eventos importados")
    
    # 2. PARTICIPANTES (todos os originais)
    participantes = df[['id_participante_sympla', 'nome', 'sobrenome', 'email']].drop_duplicates()
    participantes = participantes.rename(columns={'id_participante_sympla': 'id_participante'})
    participantes.to_sql('participantes', conn, if_exists='replace', index=False)
    print(f"✅ {len(participantes)} participantes originais importados")
    
    # 3. PARTICIPANTES ÚNICOS
    participantes_unicos_df[['id_unico', 'email', 'nome', 'sobrenome', 'total_ingressos']].to_sql(
        'participantes_unicos', conn, if_exists='replace', index=False
    )
    print(f"✅ {len(participantes_unicos_df)} participantes únicos importados")
    
    # 4. INGRESSOS (com id_unico)
    ingressos = df[['ticket_number', 'id_evento', 'id_participante_sympla', 'tipo_ingresso']].copy()
    ingressos = ingressos.rename(columns={'id_participante_sympla': 'id_participante'})
    
    # Adicionar id_unico baseado no email
    emails_df = df[['id_participante_sympla', 'email']].drop_duplicates()
    email_map = dict(zip(emails_df['id_participante_sympla'], emails_df['email']))
    
    ingressos['id_unico'] = ingressos['id_participante'].map(email_map).map(email_para_unico)
    ingressos.to_sql('ingressos', conn, if_exists='replace', index=False)
    print(f"✅ {len(ingressos)} ingressos importados")
    
    conn.close()
    
    # Exportar CSVs
    eventos.to_csv(f"{EXPORT_DIR}/eventos.csv", index=False)
    participantes.to_csv(f"{EXPORT_DIR}/participantes.csv", index=False)
    participantes_unicos_df.to_csv(f"{EXPORT_DIR}/participantes_unicos.csv", index=False)
    ingressos.to_csv(f"{EXPORT_DIR}/ingressos.csv", index=False)
    
    print("🎉 Importação concluída!")
    print(f"\n📍 Arquivos salvos em: {EXPORT_DIR}/")
    print("📍 Banco de dados: sympla_simple.db")

# EXECUTAR
if __name__ == "__main__":
    importar_dados_simples()