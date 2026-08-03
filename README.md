# 🚜 Kisan Mitra — Farmer Scheme RAG Chatbot 🌾 with Neo4j, FastAPI, & Streamlit

A production-ready **Graph Retrieval-Augmented Generation (Graph RAG)** application that converts unstructured PDF documents into an interconnected **Neo4j Knowledge Graph** and allows interactive natural language querying via a **FastAPI backend** and **Streamlit frontend**.

---

## 🌟 Key Features

* **📄 Automated PDF Graph Ingestion (`load_pdfs_to_neo4j.py`)**: Automatically processes all `.pdf` documents in the `data/` folder, extracting entities and relationships using OpenAI (`gpt-4o-mini`) in strict JSON format.
* **🕸️ Neo4j Knowledge Graph Storage**: Persists entities and directional relationships in a graph database, enabling graph-based retrieval over vector similarity.
* **⚡ FastAPI Backend (`backend.py`)**: High-performance REST API with endpoint `/chat` featuring:
  * **Pronoun Resolution & Keyword Extraction**: Uses conversation history to resolve pronouns (e.g., *he*, *she*, *it*) to specific entities.
  * **Full Graph Traversal**: Queries incoming (`←`) and outgoing (`→`) directional relationships for target entities.
* **🎈 Interactive Streamlit Frontend (`frontend.py`)**: User-friendly chat interface featuring:
  * Conversational chat memory.
  * Debug expander to inspect retrieved Knowledge Graph context.
  * Clear chat memory control.
* **🚀 Single-Command Execution (`run.py`)**: Launches both the FastAPI backend server and Streamlit frontend UI simultaneously with a single terminal command.

---

## 📁 Project Structure

```text
Graph-RAG/
├── data/                   # Directory containing input PDF files
│   ├── doc1.pdf
│   ├── doc2.pdf
│   └── doc3.pdf
├── .env                    # Environment variables (API keys & database credentials)
├── backend.py              # FastAPI backend API & Graph RAG query pipeline
├── frontend.py             # Streamlit chat interface with session memory
├── load_pdfs_to_neo4j.py   # PDF text extraction & Neo4j graph ingestion script
├── run.py                  # Single-command launcher script (FastAPI + Streamlit)
├── requirements.txt        # Python dependencies
└── README.md               # Project documentation

🛠️ Tech Stack
LLM: OpenAI (gpt-4o-mini)

Knowledge Graph: Neo4j Cloud / AuraDB

Backend API: FastAPI, Uvicorn, Pydantic

Frontend UI: Streamlit

PDF Processing: PyPDF

Database Driver: neo4j (Official Python Driver)

🚀 Getting Started
1. Prerequisites
Ensure you have:

Python 3.10+ installed.

An active OpenAI API Key.

An active Neo4j Instance (e.g., Neo4j AuraDB Free tier or local Neo4j instance).

2. Installation & Setup
Clone or navigate to the project directory:

cd Graph-RAG

Create and activate a virtual environment:

Windows:
python -m venv venv
venv\Scripts\activate

macOS/Linux:
Bash
python3 -m venv venv
source venv/bin/activate
Install dependencies:

Bash
pip install openai neo4j fastapi uvicorn streamlit pypdf python-dotenv requests

Configure Environment Variables:
Create a .env file in the project root directory with your credentials:

Code snippet
OPENAI_API_KEY=your_openai_api_key_here
NEO4J_URI=neo4j+s://<your-subdomain>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password_here
📖 Usage Instructions
Step 1: Ingest PDFs into Knowledge Graph
Place your .pdf documents into the data/ directory.

Run the ingestion script:

Bash
py load_pdfs_to_neo4j.py
This reads all PDFs in data/, extracts entities and relationships, and builds your graph database in Neo4j.

Step 2: Launch the Chatbot Application
Run the orchestrator script to start both backend and frontend:

Bash
py run.py
Backend API starts automatically on http://127.0.0.1:8000 (Interactive API docs at http://127.0.0.1:8000/docs).

Streamlit UI launches in your default browser at http://localhost:8501.

Press Ctrl+C in your terminal to cleanly shut down both servers.

🧪 Interactive API Documentation
Once the backend is running, you can inspect and test the endpoint schema directly in your browser:

Swagger UI: http://127.0.0.1:8000/docs

ReDoc: http://127.0.0.1:8000/redoc

📝 License
This project is open-source and available under the MIT License.
