import os
import json
import ssl
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="Graph RAG Backend API with Full Traversal & Memory")

ai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Neo4j Driver Setup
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

# ─────────────────────────────────────────────
# REQUEST / RESPONSE MODELS
# ─────────────────────────────────────────────
class Message(BaseModel):
    role: str
    content: str

class QueryRequest(BaseModel):
    question: str
    history: Optional[List[Message]] = []

# ─────────────────────────────────────────────
# HELPER FUNCTIONS (FROM APP.PY + MEMORY)
# ─────────────────────────────────────────────

def extract_keywords(question: str, history: List[Message]) -> List[str]:
    """Extract keywords from the user question, resolving pronouns using history."""
    recent_context = ""
    if history:
        last_turns = history[-2:]
        recent_context = "\n".join([f"{m.role}: {m.content}" for m in last_turns])

    prompt = f"""Given the recent conversation history and current question, extract core search keywords as a JSON array.
Resolve pronouns (e.g. 'he', 'she', 'it') based on context.

Recent History:
{recent_context}

Question: "{question}"

Return ONLY a JSON array of keyword strings, e.g. ["Alice", "TechCorp"]."""

    try:
        res = ai.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        text = res.choices[0].message.content.strip()
        if "```" in text:
            text = text.split("```")[1].removeprefix("json").strip()
            
        data = json.loads(text)
        if isinstance(data, dict):
            return list(data.values())[0] if data.values() else []
        return data
    except Exception as e:
        print(f"⚠️ Keyword extraction error: {e}")
        return []


def search_graph(keywords: List[str]) -> str:
    """Detailed Graph Search adapted from app.py (Incoming & Outgoing Traversal)."""
    if not keywords:
        return "No relevant keywords identified."

    results = []
    with db.session() as s:
        for kw in keywords:
            records = s.run("""
                MATCH (n:Entity) WHERE toLower(n.name) CONTAINS toLower($kw)
                OPTIONAL MATCH (n)-[r:RELATES]->(m)
                OPTIONAL MATCH (p)-[r2:RELATES]->(n)
                RETURN n.name AS entity, n.type AS type,
                       collect(DISTINCT {rel: r.type, target: m.name}) AS out,
                       collect(DISTINCT {rel: r2.type, source: p.name}) AS inc
            """, kw=kw)

            for rec in records:
                d = rec.data()
                info = f"{d['entity']} ({d['type']})"
                
                # Outgoing relations
                for o in d['out']:
                    if o['target']:
                        info += f"\n  → {d['entity']} --{o['rel']}--> {o['target']}"
                
                # Incoming relations
                for i in d['inc']:
                    if i['source']:
                        info += f"\n  ← {i['source']} --{i['rel']}--> {d['entity']}"
                
                results.append(info)

    return "\n\n".join(results) if results else "No matching info found in graph."


def generate_answer(question: str, context: str, history: List[Message]) -> str:
    """Generate final answer using Graph Context and prior chat history."""
    messages = [
        {"role": "system", "content": "You are a helpful assistant. Answer based on the provided Knowledge Graph context and conversation history. Be concise."}
    ]

    # Include recent chat history
    for msg in history[-6:]:
        messages.append({"role": msg.role, "content": msg.content})

    # Include current graph context and question
    messages.append({
        "role": "user",
        "content": f"Context:\n{context}\n\nQuestion: {question}"
    })

    res = ai.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.3
    )
    return res.choices[0].message.content

# ─────────────────────────────────────────────
# FASTAPI ENDPOINTS
# ─────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "ok", "message": "Graph RAG API is live"}

@app.post("/chat")
def chat_endpoint(request: QueryRequest):
    try:
        keywords = extract_keywords(request.question, request.history)
        graph_context = search_graph(keywords)
        answer = generate_answer(request.question, graph_context, request.history)

        return {
            "question": request.question,
            "extracted_keywords": keywords,
            "graph_context": graph_context,
            "answer": answer
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))