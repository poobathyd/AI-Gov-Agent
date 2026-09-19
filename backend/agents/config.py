"""Agent configuration — central settings for all AI agents."""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class AgentConfig:
    """Immutable configuration for the agent system."""
    # LLM settings
    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama")
    llm_model: str = os.getenv("LLM_MODEL", "llama3.2")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    
    # Generation settings
    max_tokens: int = int(os.getenv("AGENT_MAX_TOKENS", "2048"))
    temperature: float = float(os.getenv("AGENT_TEMPERATURE", "0.1"))
    
    # Vector store
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_data")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "512"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "50"))
    retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    
    # Cloud API keys (optional)
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    google_api_key: str | None = os.getenv("GOOGLE_API_KEY")
    
    # Safety
    max_requests_per_minute: int = int(os.getenv("AGENT_RATE_LIMIT", "30"))
    
    # Sectors
    supported_sectors: tuple[str, ...] = ("Education", "Healthcare", "Finance")


# Singleton config instance
config = AgentConfig()

# Sector-to-agent mapping
SECTOR_AGENTS = {
    "Education": "education_agent",
    "Healthcare": "healthcare_agent",
    "Finance": "finance_agent",
}

# Collections in the vector store
VECTOR_COLLECTIONS = {
    "regulatory_shared": "Shared regulatory corpus (DPDP, ISO 42001, NIST, OECD)",
    "regulatory_education": "Education-specific regulations (UGC, AICTE, MeitY)",
    "regulatory_healthcare": "Healthcare regulations (CDSCO, ABDM, NABH)",
    "regulatory_finance": "Finance regulations (RBI FREE-AI, SEBI, IRDAI)",
    "catalog_questions": "Embedded control library (239 questions)",
}
