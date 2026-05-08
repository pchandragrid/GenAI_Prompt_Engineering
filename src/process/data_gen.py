import logging
from src.llm.gemini_client import parse_tables_from_ddl, generate_data_for_table, quick_edit_table
from src.db.postgres import execute_ddl, insert_generated_data

logger = logging.getLogger(__name__)

def process_generation(schema_ddl: str, prompt: str, temperature: float, max_tokens: int) -> dict:
    """
    Main pipeline for data generation:
    1. Parse/Understand DDL (handled by LLM prompt implicitly or we could add an explicit parser).
    2. Generate data via LLM.
    3. Initialize DB schema (executing DDL).
    4. Insert generated data.
    """
    
    # 1. Generate data via Gemini
    logger.info("Parsing tables from DDL...")
    tables = parse_tables_from_ddl(schema_ddl)
    
    generated_data = {}
    for table_name in tables:
        logger.info(f"Generating data for table: {table_name}...")
        table_data = generate_data_for_table(
            schema_ddl=schema_ddl,
            table_name=table_name,
            existing_data=generated_data,
            prompt_instructions=prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )
        generated_data[table_name] = table_data
    
    # 2. Setup DB schema
    logger.info("Setting up Postgres schema...")
    execute_ddl(schema_ddl)
    
    # 3. Insert and persist data into Postgres
    logger.info("Inserting generated data into Postgres...")
    insert_generated_data(generated_data)
    
    logger.info("Pipeline complete.")
    return generated_data

def process_quick_edit(schema_ddl: str, table_name: str, current_data: list, edit_prompt: str, temperature: float) -> list:
    """
    Process quick edits for a specific table's data.
    Note: For a full solution we would re-sync this to Postgres.
    For this UI demo, we'll return the updated list so Streamlit can update session state.
    """
    logger.info(f"Applying quick edit to {table_name}...")
    updated_table_data = quick_edit_table(
        schema_ddl=schema_ddl,
        table_name=table_name,
        current_data=current_data,
        edit_instructions=edit_prompt,
        temperature=temperature
    )
    return updated_table_data
