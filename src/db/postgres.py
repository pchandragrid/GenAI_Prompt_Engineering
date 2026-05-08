import os
import psycopg2
from sqlalchemy import create_engine, text
import pandas as pd
import logging

logger = logging.getLogger(__name__)

def get_engine():
    # Helper to create SQLAlchemy engine
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    user = os.environ.get("POSTGRES_USER", "genai_user")
    password = os.environ.get("POSTGRES_PASSWORD", "genai_password")
    db = os.environ.get("POSTGRES_DB", "synthetic_db")
    
    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    return create_engine(url)

def execute_ddl(ddl_string: str):
    """
    Executes a DDL string to create tables in the database.
    WARNING: For a real application, dropping and recreating might be risky.
    For this practice, we assume fresh sandbox testing.
    """
    # Simple logic to drop public schema to recreate cleanly
    clean_schema_ddl = "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
    
    engine = get_engine()
    with engine.begin() as conn:
        logger.info("Cleaning up old schema...")
        conn.execute(text(clean_schema_ddl))
        logger.info("Executing DDL...")
        # Execute the provided DDL
        conn.execute(text(ddl_string))
        logger.info("DDL executed successfully.")

def insert_generated_data(data_dict: dict):
    """
    Inserts generated dictionary mapping table names to records into PostgreSQL using Pandas to_sql.
    """
    engine = get_engine()
    
    # Needs to be ordered correctly if possible, usually the dict is ordered if generated carefully,
    # but pandas append might just work if tables exist and don't violate constraints immediately.
    # Actually, bulk insert order matters for FK. We trust LLM output ordering is correct 
    # (parent first) if it generated it carefully. If not, we might need a topological sort of tables.
    
    for table_name, records in data_dict.items():
        if not records:
            continue
            
        df = pd.DataFrame(records)
        df.columns = [str(col).lower() for col in df.columns]
        logger.info(f"Inserting {len(df)} rows into {table_name}")
        
        try:
            # We use if_exists='append' to add to tables created by execute_ddl
            # index=False because records don't contain index
            df.to_sql(table_name.lower(), con=engine, if_exists='append', index=False)
        except Exception as e:
            logger.error(f"Failed inserting into {table_name}: {e}")
            raise e

def get_schema_info() -> str:
    """Extracts the database schema (tables and columns) to pass to the LLM."""
    engine = get_engine()
    query = """
    SELECT table_name, column_name, data_type 
    FROM information_schema.columns 
    WHERE table_schema = 'public'
    ORDER BY table_name, ordinal_position;
    """
    try:
        df = pd.read_sql(query, con=engine)
        if df.empty:
            return "No tables found in the database."
        
        schema_text = []
        for table, group in df.groupby('table_name'):
            columns = [f"{row['column_name']} ({row['data_type']})" for _, row in group.iterrows()]
            schema_text.append(f"Table: {table}\nColumns: {', '.join(columns)}")
        return "\n\n".join(schema_text)
    except Exception as e:
        logger.error(f"Error fetching schema: {e}")
        return "Error fetching schema."

def execute_read_query(query: str) -> pd.DataFrame:
    """Executes a read-only query and returns a pandas DataFrame."""
    if not query.strip().lower().startswith("select"):
        raise ValueError("Only SELECT queries are permitted for safety.")
        
    engine = get_engine()
    try:
        df = pd.read_sql(query, con=engine)
        return df
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        raise ValueError(f"Database error: {str(e)}")
