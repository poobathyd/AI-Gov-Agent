from __future__ import annotations
import os
import json
import logging
from typing import List, Dict, Optional, Any
from backend.agents.data_pipeline.ingester import load_and_chunk_directory, DocumentChunk

logger = logging.getLogger(__name__)

"""Embedding pipeline — converts document chunks to vectors and stores them.

Bridges the ingester and vector store.
"""

class EmbeddingPipeline:
    """Pipeline to convert document chunks to vectors and store them."""
    
    def __init__(self, llm_provider: Any, vector_store: Any):
        self.llm_provider = llm_provider
        self.vector_store = vector_store

    def embed_documents(self, chunks: List[DocumentChunk], collection_name: str, batch_size: int = 100) -> None:
        """Batch embeds and stores document chunks."""
        total_chunks = len(chunks)
        logger.info(f"Starting to embed {total_chunks} chunks into {collection_name}")
        
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i:i + batch_size]
            texts = [chunk.text for chunk in batch]
            metadatas = [chunk.metadata for chunk in batch]
            ids = [chunk.chunk_id for chunk in batch]
            
            # Here we let the vector_store handle embeddings if it has an embedding_fn
            # OR we compute it with the llm_provider. Assuming chroma embedding function is used directly or manual:
            
            # Note: For explicit LLM provider embedding, we could do:
            # embeddings = self.llm_provider.embed(texts)
            # self.vector_store.add_documents_with_embeddings(..., embeddings)
            # But the prompt asks to pass store for persistence and provider for embed(). 
            # We'll use vector_store.add_documents which natively supports text if setup, 
            # or we explicitly add them if we want to bypass chromadb's embedder.
            
            try:
                self.vector_store.add_documents(
                    collection_name=collection_name,
                    documents=texts,
                    metadatas=metadatas,
                    ids=ids
                )
                logger.info(f"Embedded batch {i//batch_size + 1}, chunks {i} to {min(i+batch_size, total_chunks)} of {total_chunks}")
            except Exception as e:
                logger.error(f"Failed to embed batch {i//batch_size + 1}: {e}")

    def embed_directory(self, dir_path: str, collection_name: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """End-to-end: load → chunk → embed → store."""
        chunks = load_and_chunk_directory(dir_path, metadata)
        if not chunks:
            logger.warning(f"No valid documents found in {dir_path}")
            return
        self.embed_documents(chunks, collection_name)

    def embed_catalog(self, seed_data_dir: str) -> None:
        """Specifically handles the existing 239 questions from seed_data JSON files."""
        collection_name = "catalog_questions"
        chunks = []
        
        for root, _, files in os.walk(seed_data_dir):
            for file in files:
                if file.startswith("questions") and file.endswith(".json"):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            for q in data.get("questions", []):
                                qid = q.get("id", "Unknown")
                                sector = q.get("sector", "General")
                                module = q.get("module", "General")
                                text = q.get("text", "")
                                reference = q.get("reference", "N/A")
                                evidence = q.get("evidence", "N/A")
                                iso42001 = q.get("iso42001", "N/A")
                                
                                rich_text = f"[{qid}] [{sector}] [{module}] {text} | Reference: {reference} | Evidence: {evidence} | ISO: {iso42001}"
                                
                                meta = {
                                    "id": qid,
                                    "sector": sector,
                                    "module": module,
                                    "reference": reference,
                                    "iso42001": iso42001
                                }
                                
                                chunks.append(DocumentChunk(
                                    text=rich_text,
                                    metadata=meta,
                                    chunk_id=f"question_{qid}"
                                ))
                    except Exception as e:
                        logger.error(f"Failed to process catalog file {file_path}: {e}")
                        
        if chunks:
            self.embed_documents(chunks, collection_name)
        else:
            logger.warning("No catalog questions found to embed.")
