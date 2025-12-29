import os
from typing import List
import openai
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_community.docstore.in_memory import InMemoryDocstore
import faiss

# Global variable to hold the vector store in memory
vector_store = None

def get_embeddings_model(api_key: str):
    return OpenAIEmbeddings(openai_api_key=api_key, model="text-embedding-3-small")

def get_vector_store(api_key: str):
    global vector_store
    if vector_store is None:
        embeddings = get_embeddings_model(api_key)
        index = faiss.IndexFlatL2(1536) # Dimension for text-embedding-3-small
        vector_store = FAISS(
            embedding_function=embeddings,
            index=index,
            docstore=InMemoryDocstore(),
            index_to_docstore_id={}
        )
    return vector_store

def store_document(filename: str, content: str, api_key: str):
    """Chunks and stores document content."""
    # Simple chunking
    from langchain.text_splitter import CharacterTextSplitter
    text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=0)
    texts = text_splitter.split_text(content)
    
    # Add metadata
    metadatas = [{"source": filename, "chunk_id": i} for i in range(len(texts))]
    
    db = get_vector_store(api_key)
    db.add_texts(texts, metadatas=metadatas)
    
    return len(texts)

def query_rag(query: str, api_key: str) -> str:
    """Retrieves context and generates an answer."""
    db = get_vector_store(api_key)
    
    # Search
    docs = db.similarity_search(query, k=3)
    context = "\n\n".join([d.page_content for d in docs])
    
    if not context:
        return "The requested information is not available in the provided dataset documentation."
    
    client = openai.OpenAI(api_key=api_key)
    
    system_prompt = (
        "You are an AI-powered Research Dataset Explanation Assistant. "
        "Answer questions strictly based on the provided context. "
        "If the info is not in the context, say so."
    )
    
    user_message = f"Context:\n{context}\n\nQuestion: {query}"
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
    )
    
    return response.choices[0].message.content
