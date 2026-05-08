import streamlit as st
import pandas as pd
import json
import io
import zipfile
from src.process.data_gen import process_generation, process_quick_edit

def get_csv_download(data_dict: dict) -> bytes:
    """Helper to zip multiple CSVs for download if there are multiple tables."""
    if not data_dict:
        return b""
    
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for table, records in data_dict.items():
            df = pd.DataFrame(records)
            csv_str = df.to_csv(index=False)
            zf.writestr(f"{table}.csv", csv_str)
            
    return zip_buffer.getvalue()

def render_data_generation_tab():
    st.header("Data Generation")
    
    # Initialize session state for storing generated data & schema
    if "generated_data" not in st.session_state:
        st.session_state.generated_data = None
    if "current_ddl" not in st.session_state:
        st.session_state.current_ddl = ""

    # Inputs section
    st.subheader("Configuration")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        prompt_input = st.text_input("Prompt", placeholder="Enter your prompt here (e.g., Generate 50 realistic users)")
        uploaded_file = st.file_uploader("Upload DDL Schema", type=['sql', 'txt', 'ddl'])
        
    with col2:
        st.markdown("**Advanced Parameters**")
        temperature = st.slider("Temperature", min_value=0.0, max_value=2.0, value=0.7, step=0.1)
        max_tokens = st.number_input("Max Tokens", min_value=100, max_value=8192, value=4096, step=100)
        
    generate_col, _, _ = st.columns([1, 4, 4])
    with generate_col:
        generate_btn = st.button("Generate", use_container_width=True)

    if generate_btn:
        if not uploaded_file:
            st.error("Please upload a DDL schema file first.")
        else:
            # Read DDL from file
            ddl_content = uploaded_file.getvalue().decode("utf-8")
            st.session_state.current_ddl = ddl_content
            
            with st.spinner("Generating synthetic data via Gemini and provisioning database..."):
                try:
                    generated_dict = process_generation(
                        schema_ddl=ddl_content,
                        prompt=prompt_input,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    st.session_state.generated_data = generated_dict
                    st.success("Data successfully generated and stored in Postgres!")
                except Exception as e:
                    st.error(f"Error during generation: {str(e)}")

    # Preview and Edit Section
    if st.session_state.generated_data:
        st.markdown("---")
        st.subheader("Data Preview")
        
        # Dropdown to select table
        tables = list(st.session_state.generated_data.keys())
        if tables:
            selected_table = st.selectbox("Select Table to Preview", tables, key="table_select")
            
            # Display dataframe
            records = st.session_state.generated_data[selected_table]
            df = pd.DataFrame(records)
            st.dataframe(df, use_container_width=True)
            
            # Quick edit section
            st.markdown(f"**Quick Edit for {selected_table}**")
            edit_prompt = st.text_input("Enter quick edit instructions...", key="edit_prompt")
            
            if st.button("Submit Edit", key="submit_edit"):
                with st.spinner("Applying edits..."):
                    try:
                        updated_records = process_quick_edit(
                            schema_ddl=st.session_state.current_ddl,
                            table_name=selected_table,
                            current_data=records,
                            edit_prompt=edit_prompt,
                            temperature=temperature
                        )
                        st.session_state.generated_data[selected_table] = updated_records
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error applying edits: {str(e)}")
                        
            # Download section
            st.markdown("---")
            zip_bytes = get_csv_download(st.session_state.generated_data)
            st.download_button(
                label="Download Generated Data (ZIP)",
                data=zip_bytes,
                file_name="generated_data.zip",
                mime="application/zip"
            )
