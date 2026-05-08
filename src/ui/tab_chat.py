import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from src.llm.guardrails import check_prompt_injection
from src.llm.gemini_client import chat_text_to_sql, generate_seaborn_code
from src.db.postgres import get_schema_info, execute_read_query

def render_chat_tab():
    st.header("Talk to your data")
    
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I am connected to your Synthetic PostgreSQL Database. How can I help you analyze it today?"}
        ]

    # Render history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if isinstance(msg["content"], str):
                st.write(msg["content"])
            elif isinstance(msg["content"], dict):
                # Custom rendering for SQL execution blocks
                if "sql" in msg["content"] and msg["content"]["sql"]:
                    st.code(msg["content"]["sql"], language="sql")
                if "df" in msg["content"]:
                    st.dataframe(msg["content"]["df"])
                if "fig" in msg["content"]:
                    st.pyplot(msg["content"]["fig"])
                if "reasoning" in msg["content"]:
                    st.write(msg["content"]["reasoning"])

    if prompt := st.chat_input("Ask a question about your data..."):
        # 1. Show user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        # 2. Assistant response
        with st.chat_message("assistant"):
            with st.spinner("Analyzing request..."):
                # Guardrails check
                is_safe = check_prompt_injection(prompt)
                if not is_safe:
                    error_msg = "I'm sorry, but I can only answer questions related to querying your database. Please stay on topic."
                    st.warning(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                    return

                # Fetch schema
                schema_info = get_schema_info()
                
                # Ask LLM for SQL
                response_data = chat_text_to_sql(schema_info, st.session_state.messages, prompt)
                sql_query = response_data.get("sql_query", "")
                reasoning = response_data.get("reasoning", "")
                
                output_block = {"reasoning": reasoning}
                
                df = None
                if sql_query:
                    st.code(sql_query, language="sql")
                    output_block["sql"] = sql_query
                    try:
                        df = execute_read_query(sql_query)
                        st.dataframe(df)
                        output_block["df"] = df
                    except Exception as e:
                        st.error(f"SQL Error: {e}")
                        output_block["reasoning"] += f"\n\nError executing query: {e}"
                
                # Check if visualization requested
                plot_keywords = ["plot", "chart", "graph", "visualize", "bar", "line", "scatter", "pie"]
                if df is not None and not df.empty and any(word in prompt.lower() for word in plot_keywords):
                    with st.spinner("Generating visualization..."):
                        code = generate_seaborn_code(df.head(10).to_string(), prompt)
                        # Secure execution namespace
                        local_vars = {"df": df, "sns": sns, "plt": plt}
                        try:
                            # Execute the LLM's plotting code
                            exec(code, {}, local_vars)
                            fig = local_vars.get("fig")
                            if fig:
                                st.pyplot(fig)
                                output_block["fig"] = fig
                            else:
                                st.error("Plot generation failed (no `fig` variable found).")
                        except Exception as e:
                            st.error(f"Failed to generate plot: {e}")
                
                st.write(reasoning)
                st.session_state.messages.append({"role": "assistant", "content": output_block})
