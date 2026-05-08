# Data Assistant - Synthetic Data Conversational Analytics

Welcome to the **Data Assistant**, a powerful Streamlit-based application designed for Synthetic Data Generation and Conversational Analytics. This project integrates a robust Text-to-SQL pipeline with **Google Gemini 2.0 Flash**, allowing users to generate complex synthetic datasets and naturally "Talk to their Data" using AI.

🎥 **[Watch the Demo Video](https://drive.google.com/file/d/1O4JJK0D1r3eCRopORo5sKgxnd3X3wE30/view?usp=sharing)**

## 🌟 Project Overview

This tool empowers data scientists and analysts to quickly generate synthetic tabular data stored in a PostgreSQL database, and then interact with that data via a natural language chat interface. It safely translates user questions into SQL queries, executes them, and even generates dynamic visual plots (using Seaborn and Matplotlib) based on the results.

## 🚀 Key Features & Architecture

The application is split into two primary modules (accessible via the sidebar navigation):

- **Data Generation**
  A dedicated interface to configure, generate, and ingest synthetic datasets directly into the underlying PostgreSQL database.
- **Talk to Your Data**
  A state-of-the-art conversational interface featuring:
  - **Text-to-SQL Pipeline**: Uses Gemini 2.0 Flash to translate natural language queries into executable SQL.
  - **Safety Guardrails**: Implements strict validation to prevent malicious SQL injections and ensure safe data retrieval.
  - **Dynamic Visualizations**: Automatically generates relevant charts and graphs using Seaborn/Matplotlib for seamless visual analytics.
- **Observability**: Fully integrated with Langfuse to trace LLM executions and measure query performance.

## 🛠️ Setup and Installation

### 1. Configuration

Create a `.env` file in the root directory based on the expected environment variables. The system requires Google Cloud / Gemini API keys and PostgreSQL credentials:

```env
# Google Cloud & Gemini Config
GCP_PROJECT_ID=your_gcp_project_id
GCP_LOCATION=us-central1
GEMINI_API_KEY=your_gemini_api_key

# PostgreSQL Database Config
POSTGRES_USER=genai_user
POSTGRES_PASSWORD=genai_password
POSTGRES_DB=synthetic_db
POSTGRES_HOST=localhost  # Use 'db' if running inside docker
POSTGRES_PORT=5432

# Optional: Langfuse for Observability
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com
```

### 2. Docker Deployment (Recommended)

The easiest way to run the application along with the PostgreSQL database is using Docker Compose:

```bash
docker-compose up --build -d
```
This will spin up both the `genai-streamlit-app` container and the `genai-postgres-db` container. 
The application will be accessible at `http://localhost:8501`.

### 3. Local Development Setup

If you prefer to run the Streamlit app locally (ensure you have a PostgreSQL instance running):

```bash
# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

## 📁 Repository Structure

- `app.py`: The main Streamlit entry point defining the layout and navigation.
- `src/ui/`: Contains the UI components for the **Data Generation** (`tab_generate.py`) and **Talk to your data** (`tab_chat.py`) tabs.
- `src/llm/`: Contains the Gemini integration and Text-to-SQL logic.
- `src/db/`: Database connection and schema management utilities.
- `src/process/`: Logic for data synthesis and safety validation guardrails.
- `docker-compose.yml`: Configuration to orchestrate the Streamlit app and PostgreSQL database.
- `requirements.txt`: Python dependencies.
