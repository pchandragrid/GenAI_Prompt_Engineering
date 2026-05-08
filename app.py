import streamlit as st
from dotenv import load_dotenv
import os

# Load environment variables (mostly for local development outside docker if needed)
load_dotenv()

st.set_page_config(page_title="Data Assistant", layout="wide")

# Import UI Tabs
from src.ui.tab_generate import render_data_generation_tab
from src.ui.tab_chat import render_chat_tab

def main():
    st.sidebar.title("Data Assistant")
    
    # Create the navigation in the sidebar
    tabs = ["Data Generation", "Talk to your data"]
    selection = st.sidebar.radio("Navigation", tabs)
    
    if selection == "Data Generation":
        render_data_generation_tab()
    elif selection == "Talk to your data":
        render_chat_tab()

if __name__ == "__main__":
    main()
