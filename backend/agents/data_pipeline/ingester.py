from __future__ import annotations
import os
import re
import yaml
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

logger = logging.getLogger(__name__)

"""Document ingester — loads, chunks, and prepares regulatory texts for embedding.

Supports: plain text, markdown, PDF, and DOCX files.
"""

@dataclass
class DocumentChunk:
    text: str
    metadata: Dict[str, Any]
    chunk_id: str

def parse_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """Extract YAML frontmatter from markdown files."""
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', text, re.DOTALL)
    if match:
        try:
            frontmatter = yaml.safe_load(match.group(1)) or {}
            content = match.group(2)
            return frontmatter, content
        except yaml.YAMLError as e:
            logger.warning(f"Failed to parse frontmatter: {e}")
    return {}, text

def load_document(path: str) -> str:
    """Load text from .txt, .md, .pdf, .docx files."""
    ext = os.path.splitext(path)[1].lower()
    
    if ext in ['.txt', '.md']:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
            
    elif ext == '.pdf':
        if pypdf is None:
            raise ImportError("pypdf is not installed. Required for PDF extraction.")
        text = []
        with open(path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text.append(extracted)
        return "\n".join(text)
        
    elif ext == '.docx':
        if docx is None:
            raise ImportError("python-docx is not installed. Required for DOCX extraction.")
        doc = docx.Document(path)
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])
        
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50, metadata: Optional[Dict[str, Any]] = None) -> List[DocumentChunk]:
    """Smart chunking: prefers splitting at paragraph/section boundaries."""
    metadata = metadata or {}
    
    # Simple whitespace split for now, can be improved with recursive character splitting
    words = text.split()
    chunks = []
    
    if not words:
        return chunks

    i = 0
    chunk_index = 0
    while i < len(words):
        chunk_words = words[i:i + chunk_size]
        chunk_text_str = " ".join(chunk_words)
        
        chunk_meta = metadata.copy()
        chunk_meta["chunk_index"] = chunk_index
        
        chunk_id = f"{metadata.get('source_file', 'unknown')}_chunk_{chunk_index}"
        
        chunks.append(DocumentChunk(
            text=chunk_text_str,
            metadata=chunk_meta,
            chunk_id=chunk_id
        ))
        
        i += chunk_size - overlap
        chunk_index += 1
        
    # Update total_chunks metadata
    for chunk in chunks:
        chunk.metadata["total_chunks"] = len(chunks)
        
    return chunks

def load_and_chunk_directory(dir_path: str, metadata: Optional[Dict[str, Any]] = None) -> List[DocumentChunk]:
    """Recursively processes all supported files in a directory."""
    all_chunks = []
    base_metadata = metadata or {}
    
    for root, _, files in os.walk(dir_path):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext not in ['.txt', '.md', '.pdf', '.docx']:
                continue
                
            file_path = os.path.join(root, file)
            file_meta = base_metadata.copy()
            file_meta["source_file"] = file_path
            
            # Infer sector, framework, jurisdiction from directory structure naive approach
            rel_path = os.path.relpath(file_path, dir_path)
            parts = rel_path.split(os.sep)
            if len(parts) > 1:
                file_meta["category_hint"] = parts[0]
                
            try:
                text = load_document(file_path)
                if ext == '.md':
                    frontmatter, text = parse_frontmatter(text)
                    file_meta.update(frontmatter)
                    
                chunks = chunk_text(text, metadata=file_meta)
                all_chunks.extend(chunks)
            except Exception as e:
                logger.error(f"Failed to process {file_path}: {e}")
                
    return all_chunks
