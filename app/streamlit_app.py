import os
import sys
import time
import json
import requests
from typing import Dict, Any, List

import streamlit as st

# Constants
API_URL = "http://localhost:8000"

# Set page config
st.set_page_config(
    page_title="Air-Gapped RAG System",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
    <style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .source-box {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 10px;
        margin-bottom: 10px;
    }
    .source-title {
        font-weight: bold;
        margin-bottom: 5px;
    }
    .response-time {
        font-size: 0.8rem;
        color: #888;
        text-align: right;
    }
    </style>
""", unsafe_allow_html=True)

# Title
st.title("🔒 Air-Gapped RAG System")
st.markdown("Secure Document Question Answering without Internet Connection")

# Initialize session state variables
if "messages" not in st.session_state:
    st.session_state.messages = []
    
if "contexts" not in st.session_state:
    st.session_state.contexts = []

# Add sidebar
with st.sidebar:
    st.header("Settings")
    use_rag = st.checkbox("Use RAG", value=True, help="Enable Retrieval Augmented Generation")
    max_context_docs = st.slider("Max Context Documents", min_value=1, max_value=10, value=4, 
                               help="Maximum number of documents to retrieve from the vector store")
    temperature = st.slider("Temperature", min_value=0.1, max_value=1.0, value=0.7, step=0.1,
                          help="Controls randomness in generation (higher = more random)")
    max_tokens = st.slider("Max Tokens", min_value=128, max_value=2048, value=512, step=128,
                         help="Maximum number of tokens in the generated response")
    
    st.divider()
    
    st.header("Actions")
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.session_state.contexts = []
        st.experimental_rerun()

# Display chat messages
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # If it's an assistant message, also show the context and processing time
        if message["role"] == "assistant" and i < len(st.session_state.contexts):
            context = st.session_state.contexts[i]
            if context:
                with st.expander("View sources"):
                    for j, doc in enumerate(context, 1):
                        st.markdown(f"""
                        <div class="source-box">
                            <div class="source-title">Source {j}</div>
                            {doc.get('content', '')}
                            <div><em>Source: {doc.get('metadata', {}).get('source', 'Unknown')}</em></div>
                        </div>
                        """, unsafe_allow_html=True)
                
                # Show processing time if available
                if "processing_time" in message:
                    st.markdown(f"""
                    <div class="response-time">
                        Response generated in {message["processing_time"]:.2f} seconds
                    </div>
                    """, unsafe_allow_html=True)

# Chat input
if prompt := st.chat_input("Ask a question about your documents..."):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Display assistant response with a spinner while waiting
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Prepare request payload
                payload = {
                    "query": prompt,
                    "use_rag": use_rag,
                    "max_context_docs": max_context_docs,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                
                # Make request to API
                response = requests.post(f"{API_URL}/query", json=payload, timeout=120)
                
                if response.status_code == 200:
                    result = response.json()
                    answer = result["answer"]
                    context = result.get("context", [])
                    processing_time = result.get("processing_time", 0)
                    
                    # Display the response
                    st.markdown(answer)
                    
                    # Store the full message with processing time
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": answer,
                        "processing_time": processing_time
                    })
                    
                    # Store the context
                    st.session_state.contexts.append(context)
                    
                    # Display context if available
                    if context:
                        with st.expander("View sources"):
                            for j, doc in enumerate(context, 1):
                                st.markdown(f"""
                                <div class="source-box">
                                    <div class="source-title">Source {j}</div>
                                    {doc.get('content', '')}
                                    <div><em>Source: {doc.get('metadata', {}).get('source', 'Unknown')}</em></div>
                                </div>
                                """, unsafe_allow_html=True)
                        
                        st.markdown(f"""
                        <div class="response-time">
                            Response generated in {processing_time:.2f} seconds
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    error_msg = f"Error: {response.status_code} - {response.text}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                    st.session_state.contexts.append([])
                    
            except Exception as e:
                error_msg = f"Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                st.session_state.contexts.append([]) 