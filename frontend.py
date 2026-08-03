import streamlit as st
import requests

st.set_page_config(page_title="Kisan Mitra — Farmer Scheme RAG Chatbot", page_icon="🚜", layout="wide")
st.title("🚜 Kisan Mitra — Farmer Scheme RAG Chatbot 🌾")
st.caption("Powered by FastAPI, Neo4j, Streamlit & Conversational Memory")

API_URL = "http://127.0.0.1:8000/chat"

# 1. Initialize Chat History Session State
if "messages" not in st.session_state:
    st.session_state.messages = []

# 2. Sidebar Controls
with st.sidebar:
    st.header("Settings & Memory")
    show_debug = st.checkbox("Show Graph Context Debug Info", value=True)
    
    st.markdown(f"**Total Chat Turns:** {len(st.session_state.messages)}")
    if st.button("🗑️ Clear Chat Memory"):
        st.session_state.messages = []
        st.rerun()

# 3. Render Existing Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "context" in msg and show_debug and msg["role"] == "assistant":
            with st.expander("🔍 Retrieved Graph Context"):
                st.code(msg["context"])

# 4. User Input
if user_input := st.chat_input("Ask a question (e.g. 'Who is Alice?', 'Who does she report to?')..."):
    
    # Display user input
    with st.chat_message("user"):
        st.markdown(user_input)

    # Prepare chat history payload (formatting for API schema)
    history_payload = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in st.session_state.messages
    ]

    # Add user message to session state
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Call FastAPI backend with question AND history
    with st.chat_message("assistant"):
        with st.spinner("Thinking & searching knowledge graph..."):
            try:
                payload = {
                    "question": user_input,
                    "history": history_payload
                }
                
                response = requests.post(API_URL, json=payload, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    answer = data.get("answer", "No response received.")
                    context = data.get("graph_context", "No context.")

                    st.markdown(answer)
                    if show_debug:
                        with st.expander("🔍 Retrieved Graph Context"):
                            st.code(context)

                    # Save assistant response to session memory
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "context": context
                    })
                else:
                    st.error(f"Error {response.status_code}: {response.text}")
            except Exception as e:
                st.error(f"Failed to connect to backend API: {e}")