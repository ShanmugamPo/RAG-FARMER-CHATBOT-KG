import os
import glob
import json
import ssl
from pypdf import PdfReader
from openai import OpenAI
from neo4j import GraphDatabase
from dotenv import load_dotenv

# 1. Load Environment Variables & Setup Drivers
load_dotenv()

ai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

raw_uri = os.getenv("NEO4J_URI", "")
clean_uri = raw_uri.replace("neo4j+s://", "neo4j://").replace("neo4j+ssc://", "neo4j://").replace("bolt+s://", "bolt://")

db = GraphDatabase.driver(
    clean_uri,
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
    ssl_context=ssl_context
)

# 2. Automatically Scan & Parse PDFs from data/ Folder
def load_pdfs_from_folder(folder_path="data"):
    # Find all .pdf files in the specified folder
    pdf_paths = glob.glob(os.path.join(folder_path, "*.pdf"))
    
    if not pdf_paths:
        print(f"⚠️ No PDF files found in '{folder_path}/' directory!")
        return []
        
    print(f"📂 Found {len(pdf_paths)} PDF(s) in '{folder_path}/':")
    for p in pdf_paths:
        print(f"   • {p}")
    print()

    chunks = []
    for path in pdf_paths:
        print(f"📖 Reading {os.path.basename(path)}...")
        reader = PdfReader(path)
        pdf_text = ""
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pdf_text += text + "\n"
        
        # Split text by paragraphs/double linebreaks
        raw_chunks = [c.strip() for c in pdf_text.split("\n\n") if len(c.strip()) > 40]
        chunks.extend(raw_chunks)
        
    print(f"\n📄 Extracted {len(chunks)} total text chunks from PDFs.\n")
    return chunks

# 3. Extract Graph Data with LLM
def extract_graph_elements(text: str):
    prompt = f"""Extract entities and relations from the text.
You MUST output a valid JSON object matching this structure:
{{
  "entities": [{{"name": "EntityName", "type": "EntityType"}}],
  "relations": [{{"source": "SourceName", "relation": "RELATION_TYPE", "target": "TargetName"}}]
}}

Text to analyze:
{text}"""

    try:
        response = ai.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a helpful assistant that extracts graph data in JSON format."},
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )
        return json.loads(response.choices[0].message.content.strip())
    except Exception as err:
        print(f"❌ Error during LLM Extraction: {err}")
        return {"entities": [], "relations": []}

# 4. Save Extracted Elements to Neo4j
def load_to_neo4j(entities, relations):
    if not entities and not relations:
        print("⚠️ Nothing new to insert.")
        return

    with db.session() as session:
        for entity in entities:
            session.run(
                "MERGE (n:Entity {name: $name}) SET n.type = $type",
                name=entity["name"],
                type=entity["type"]
            )
            
        for rel in relations:
            session.run(
                """
                MATCH (a:Entity {name: $src}), (b:Entity {name: $tgt})
                MERGE (a)-[:RELATES {type: $rel}]->(b)
                """,
                src=rel["source"],
                rel=rel["relation"],
                tgt=rel["target"]
            )

# 5. Pipeline Execution
if __name__ == "__main__":
    print("🚀 Starting PDF Graph RAG Ingestion Pipeline...\n")
    
    # Reads all files inside data/
    chunks = load_pdfs_from_folder("data")

    if chunks:
        all_entities, all_relations = [], []
        seen_entities, seen_relations = set(), set()

        for i, chunk in enumerate(chunks):
            print(f"🧠 Extracting graph data from chunk {i+1}/{len(chunks)}...")
            data = extract_graph_elements(chunk)
            
            for e in data.get("entities", []):
                if e["name"] not in seen_entities:
                    seen_entities.add(e["name"])
                    all_entities.append(e)
                    
            for r in data.get("relations", []):
                key = (r["source"], r["relation"], r["target"])
                if key not in seen_relations:
                    seen_relations.add(key)
                    all_relations.append(r)

        print(f"\n💾 Inserting {len(all_entities)} unique entities & {len(all_relations)} unique relations into Neo4j...")
        load_to_neo4j(all_entities, all_relations)
        
        print("\n✅ Ingestion complete! Your Knowledge Graph is updated.")
        
    db.close()