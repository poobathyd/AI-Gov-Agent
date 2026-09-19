from __future__ import annotations
import os
import logging
from dataclasses import dataclass
from typing import List, Dict, Optional, Any

try:
    import chromadb
    from chromadb.api.models.Collection import Collection
except ImportError:
    chromadb = None
    Collection = Any

logger = logging.getLogger(__name__)

"""Vector store manager — ChromaDB-based semantic search for regulatory knowledge.

Manages collections for regulatory corpus and the 239-question control library.
"""

@dataclass
class SearchResult:
    document: str
    metadata: Dict[str, Any]
    distance: float
    id: str

class VectorStoreManager:
    """Manages collections for regulatory texts using ChromaDB."""
    
    def __init__(self, persist_dir: str, embedding_fn: Any = None):
        if chromadb is None:
            raise ImportError("chromadb package is not installed.")
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.embedding_fn = embedding_fn

    def get_or_create_collection(self, name: str) -> Collection:
        """Get or create a ChromaDB collection."""
        try:
            return self.client.get_or_create_collection(name=name, embedding_function=self.embedding_fn)
        except Exception as e:
            logger.error(f"Failed to get/create collection {name}: {e}")
            raise

    def add_documents(self, collection_name: str, documents: List[str], metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        """Upsert documents into a collection."""
        try:
            collection = self.get_or_create_collection(collection_name)
            collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(documents)} documents to {collection_name}")
        except Exception as e:
            logger.error(f"Failed to add documents to {collection_name}: {e}")
            raise

    def search(self, collection_name: str, query: str, n_results: int = 5, where: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Perform semantic search on a collection."""
        try:
            collection = self.get_or_create_collection(collection_name)
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where
            )
            
            search_results = []
            if results and results.get("documents") and len(results["documents"]) > 0:
                docs = results["documents"][0]
                metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
                dists = results["distances"][0] if results.get("distances") else [0.0] * len(docs)
                ids = results["ids"][0] if results.get("ids") else [""] * len(docs)
                
                for doc, meta, dist, doc_id in zip(docs, metas, dists, ids):
                    search_results.append(SearchResult(
                        document=doc,
                        metadata=meta or {},
                        distance=dist,
                        id=doc_id
                    ))
            return search_results
        except Exception as e:
            logger.error(f"Search failed in {collection_name}: {e}")
            raise

    def delete_collection(self, name: str) -> None:
        """Delete a collection."""
        try:
            self.client.delete_collection(name)
            logger.info(f"Deleted collection {name}")
        except Exception as e:
            logger.error(f"Failed to delete collection {name}: {e}")

    def collection_stats(self, name: str) -> Dict[str, Any]:
        """Get statistics for a collection."""
        try:
            collection = self.get_or_create_collection(name)
            return {
                "count": collection.count(),
                "name": collection.name
            }
        except Exception as e:
            logger.error(f"Failed to get stats for {name}: {e}")
            return {"count": 0, "name": name, "error": str(e)}

    def search_across_collections(self, query: str, collections: List[str], n_results: int = 5) -> List[SearchResult]:
        """Perform federated search across multiple collections."""
        all_results = []
        for coll_name in collections:
            try:
                res = self.search(coll_name, query, n_results=n_results)
                all_results.extend(res)
            except Exception as e:
                logger.warning(f"Skipping collection {coll_name} due to error: {e}")
                
        # Sort by distance (lower is closer in Chroma default L2 space)
        all_results.sort(key=lambda x: x.distance)
        return all_results[:n_results]
