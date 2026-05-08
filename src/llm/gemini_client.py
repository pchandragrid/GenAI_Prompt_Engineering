import os
import json
from google import genai
from google.genai import types
from langfuse.decorators import observe
import logging

logger = logging.getLogger(__name__)

def get_client():
    project_id = os.environ.get("GCP_PROJECT_ID")
    location = os.environ.get("GCP_LOCATION")
    
    if project_id and location:
        logger.info(f"Using Vertex AI with project {project_id} and location {location}")
        return genai.Client(vertexai=True, project=project_id, location=location)
    else:
        logger.warning("No GCP_PROJECT_ID found, falling back to GEMINI_API_KEY")
        # Ensure GEMINI_API_KEY is in env
        return genai.Client()

@observe(name="parse_tables_from_ddl")
def parse_tables_from_ddl(schema_ddl: str) -> list:
    """Reads DDL and returns a JSON list of table names in dependency order (parents first)."""
    client = get_client()
    system_instruction = (
        "You are a database expert. Analyze the DDL and return ONLY a JSON list of string table names. "
        "The order MUST be parent tables first, then child tables (to satisfy foreign keys). "
        "Do not include anything else."
    )
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=f"DDL:\n{schema_ddl}",
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.1,
            response_mime_type="application/json"
        )
    )
    return json.loads(response.text)

@observe(name="generate_data_for_table")
def generate_data_for_table(schema_ddl: str, table_name: str, existing_data: dict, prompt_instructions: str, temperature: float, max_tokens: int) -> list:
    """Generates synthetic data for a single table."""
    client = get_client()
    system_instruction = (
        "You are an expert synthetic data generator. Generate realistic data for the requested table honoring the DDL. "
        "CRITICAL: If the target table has a foreign key referencing a parent table, YOU MUST pick valid IDs ONLY from the 'Previously Generated Data' section. Do NOT invent foreign key IDs that do not exist in the parent tables! "
        "CRITICAL: Output MUST be a valid JSON list of dictionaries representing the rows. "
        "CRITICAL: Strictly obey the row count! If the user asks for 50 rows, generate exactly 50 rows. Count them!"
    )
    
    # Context of previously generated data so FKs match
    context_str = ""
    for t_name, t_data in existing_data.items():
        if t_data and isinstance(t_data, list) and len(t_data) > 0:
            # Try to extract just the keys to save space and make it obvious
            keys = [list(row.values())[0] for row in t_data] # Usually first column is PK
            context_str += f"Table '{t_name}' existing primary keys: {keys}\n"
            context_str += f"Table '{t_name}' sample row: {json.dumps(t_data[0])}\n\n"
        
    user_prompt = (
        f"Schema DDL:\n{schema_ddl}\n\n"
        f"Previously Generated Data:\n{context_str}\n"
        f"Target Table to Generate: {table_name}\n"
        f"Instructions:\n{prompt_instructions}"
    )
    
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_tokens,
            response_mime_type="application/json"
        )
    )
    try:
        return json.loads(response.text)
    except Exception as e:
        logger.error(f"Failed to generate for {table_name}: {e}")
        return []

@observe(name="quick_edit_table")
def quick_edit_table(schema_ddl: str, table_name: str, current_data: list, edit_instructions: str, temperature: float = 0.4) -> list:
    """
    Applies quick edits to a specific table's data based on instructions.
    """
    client = get_client()
    
    system_instruction = (
        "You are an expert database administrator. You will be acting on one specific table. "
        "You will receive the database schema for context, the table's current JSON data, and edit instructions. "
        "Your goal is to apply the edits and return the updated JSON array for that table only. "
        "Only valid JSON is acceptable."
    )
    
    user_prompt = (
        f"Schema DDL:\n{schema_ddl}\n\n"
        f"Table to edit: {table_name}\n"
        f"Current Data:\n{json.dumps(current_data, indent=2)}\n\n"
        f"Edit instructions: {edit_instructions}"
    )
    
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json"
        )
    )
    
    try:
        data = json.loads(response.text)
        return data
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON from Gemini edit response: {response.text}")
        raise ValueError(f"Gemini did not return valid JSON: {str(e)}")

@observe(name="chat_text_to_sql")
def chat_text_to_sql(schema_info: str, history: list, user_query: str) -> dict:
    """Generates a SQL query and reasoning based on natural language."""
    client = get_client()
    
    system_instruction = (
        "You are an expert PostgreSQL data analyst. "
        "You will be provided with the current database schema. "
        "Your job is to translate the user's natural language question into a valid PostgreSQL SELECT query. "
        "Only generate SELECT statements. No updates or deletes. "
        "Return a JSON object with two keys: "
        "'sql_query': the raw SQL string (or empty string if not possible), "
        "'reasoning': a conversational explanation of what the query does or answering the user if no query is needed."
    )
    
    # Format history for LLM context
    history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history[-5:]]) # Last 5 messages
    
    user_prompt = f"Schema:\n{schema_info}\n\nRecent History:\n{history_text}\n\nUser Question:\n{user_query}"
    
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.1,
            response_mime_type="application/json"
        )
    )
    
    try:
        return json.loads(response.text)
    except Exception as e:
        logger.error(f"Failed to parse text-to-sql JSON: {e}")
        return {"sql_query": "", "reasoning": "I had trouble generating the SQL for that request."}

@observe(name="generate_seaborn_code")
def generate_seaborn_code(df_sample: str, user_query: str) -> str:
    """Generates a Python snippet using Seaborn/Matplotlib to plot the dataframe."""
    client = get_client()
    
    system_instruction = (
        "You are a Python data visualization expert. "
        "Given a sample of a pandas DataFrame (named `df`) and a user's request for a plot, "
        "write a complete, self-contained Python script to create the plot using Seaborn or Matplotlib. "
        "Do NOT include `df = pd.DataFrame(...)` as `df` will already exist in the local namespace. "
        "Store the final matplotlib figure in a variable named `fig`. "
        "Return ONLY the raw python code. No markdown formatting, no backticks."
    )
    
    user_prompt = f"Data Sample:\n{df_sample}\n\nUser Request:\n{user_query}"
    
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.1
        )
    )
    
    code = response.text.replace("```python", "").replace("```", "").strip()
    return code
