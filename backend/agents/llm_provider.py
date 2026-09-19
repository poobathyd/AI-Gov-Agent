from __future__ import annotations
import abc
import time
import logging
from typing import Dict, List, Optional, Any
import tiktoken

try:
    import ollama
except ImportError:
    ollama = None

try:
    import openai
except ImportError:
    openai = None

logger = logging.getLogger(__name__)

class LLMUnavailableError(Exception):
    """Exception raised when the LLM provider is unreachable."""
    pass

class LLMGenerationError(Exception):
    """Exception raised when the LLM provider fails to generate an output."""
    pass

class LLMProvider(abc.ABC):
    """Unified LLM provider base class."""

    @abc.abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text from a single prompt."""
        pass

    @abc.abstractmethod
    def chat(self, messages: List[Dict[str, str]]) -> str:
        """Generate text from a list of chat messages."""
        pass

    @abc.abstractmethod
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        pass

    def count_tokens(self, text: str, model: str = "cl100k_base") -> int:
        """Count tokens in a text using tiktoken."""
        try:
            encoding = tiktoken.encoding_for_model(model)
        except Exception:
            encoding = tiktoken.get_encoding("cl100k_base")
        return len(encoding.encode(text))

class OllamaProvider(LLMProvider):
    """Local LLM provider using Ollama."""
    
    def __init__(self, model: str = "llama3.2", embedding_model: str = "nomic-embed-text"):
        if ollama is None:
            raise ImportError("ollama package is not installed.")
        self.model = model
        self.embedding_model = embedding_model

        # Auto-resolve model tag against installed models in Ollama
        try:
            available = [m.model for m in ollama.list().models]
            if available:
                if self.model not in available:
                    matched = False
                    for a in available:
                        base_a = a.split(":")[0]
                        base_m = self.model.split(":")[0]
                        if a.startswith(self.model) or self.model.startswith(base_a) or base_m in base_a:
                            self.model = a
                            matched = True
                            break
                    if not matched:
                        self.model = available[0]
            logger.info(f"[Ollama] Active model resolved: {self.model}")
        except Exception as e:
            logger.warning(f"[Ollama] Could not query model list: {e}")

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        start_time = time.time()
        try:
            options: Dict[str, Any] = {}
            if system_prompt:
                options["system"] = system_prompt
            response = ollama.generate(model=self.model, prompt=prompt, options=options)
            latency = time.time() - start_time
            tokens = self.count_tokens(response.get("response", ""))
            logger.info(f"[Ollama] generate | Model: {self.model} | Latency: {latency:.2f}s | Tokens: {tokens}")
            return response.get("response", "")
        except Exception as e:
            logger.error(f"[Ollama] generate failed: {e}")
            raise LLMGenerationError(f"Ollama generation failed: {e}") from e

    def chat(self, messages: List[Dict[str, str]], options: Optional[Dict[str, Any]] = None) -> str:
        start_time = time.time()
        try:
            chat_opts: Dict[str, Any] = {"num_predict": 300, "temperature": 0.2}
            if options:
                chat_opts.update(options)
            response = ollama.chat(model=self.model, messages=messages, options=chat_opts)
            latency = time.time() - start_time
            content = response.get("message", {}).get("content", "")
            tokens = self.count_tokens(content)
            logger.info(f"[Ollama] chat | Model: {self.model} | Latency: {latency:.2f}s | Tokens: {tokens}")
            return content
        except Exception as e:
            logger.error(f"[Ollama] chat failed: {e}")
            raise LLMGenerationError(f"Ollama chat failed: {e}") from e

    def embed(self, texts: List[str]) -> List[List[float]]:
        start_time = time.time()
        try:
            embeddings = []
            for text in texts:
                res = ollama.embeddings(model=self.embedding_model, prompt=text)
                embeddings.append(res.get("embedding", []))
            latency = time.time() - start_time
            logger.info(f"[Ollama] embed | Model: {self.embedding_model} | Latency: {latency:.2f}s | Items: {len(texts)}")
            return embeddings
        except Exception as e:
            logger.error(f"[Ollama] embed failed: {e}")
            raise LLMGenerationError(f"Ollama embedding failed: {e}") from e

class OpenAIProvider(LLMProvider):
    """Cloud LLM provider using OpenAI (stubbed)."""
    
    def __init__(self, api_key: str, model: str = "gpt-4", embedding_model: str = "text-embedding-3-small"):
        if openai is None:
            raise ImportError("openai package is not installed.")
        self.client = openai.Client(api_key=api_key)
        self.model = model
        self.embedding_model = embedding_model

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages)

    def chat(self, messages: List[Dict[str, str]]) -> str:
        start_time = time.time()
        try:
            response = self.client.chat.completions.create(model=self.model, messages=messages)
            latency = time.time() - start_time
            content = response.choices[0].message.content or ""
            tokens = response.usage.completion_tokens if response.usage else self.count_tokens(content)
            logger.info(f"[OpenAI] chat | Model: {self.model} | Latency: {latency:.2f}s | Tokens: {tokens}")
            return content
        except Exception as e:
            logger.error(f"[OpenAI] chat failed: {e}")
            raise LLMGenerationError(f"OpenAI chat failed: {e}") from e

    def embed(self, texts: List[str]) -> List[List[float]]:
        start_time = time.time()
        try:
            response = self.client.embeddings.create(input=texts, model=self.embedding_model)
            embeddings = [data.embedding for data in response.data]
            latency = time.time() - start_time
            logger.info(f"[OpenAI] embed | Model: {self.embedding_model} | Latency: {latency:.2f}s | Items: {len(texts)}")
            return embeddings
        except Exception as e:
            logger.error(f"[OpenAI] embed failed: {e}")
            raise LLMGenerationError(f"OpenAI embedding failed: {e}") from e

class FallbackProvider(LLMProvider):
    """Tries Ollama first, falls back to OpenAI if unavailable."""
    def __init__(self, primary: LLMProvider, secondary: LLMProvider):
        self.primary = primary
        self.secondary = secondary

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            return self.primary.generate(prompt, system_prompt)
        except Exception as e:
            logger.warning(f"Primary provider failed: {e}. Falling back to secondary.")
            return self.secondary.generate(prompt, system_prompt)

    def chat(self, messages: List[Dict[str, str]]) -> str:
        try:
            return self.primary.chat(messages)
        except Exception as e:
            logger.warning(f"Primary provider failed: {e}. Falling back to secondary.")
            return self.secondary.chat(messages)

    def embed(self, texts: List[str]) -> List[List[float]]:
        try:
            return self.primary.embed(texts)
        except Exception as e:
            logger.warning(f"Primary provider failed: {e}. Falling back to secondary.")
            return self.secondary.embed(texts)

def get_provider(config: Optional[Dict[str, Any]] = None) -> LLMProvider:
    """Factory function to get the appropriate LLM provider."""
    config = config or {}
    use_cloud = config.get("use_cloud", False)
    openai_key = config.get("openai_api_key")
    model_name = config.get("llm_model") or os.getenv("LLM_MODEL", "llama3.2")
    
    ollama_provider = None
    try:
        ollama_provider = OllamaProvider(model=model_name)
    except Exception as e:
        logger.warning(f"Ollama not initialized: {e}")

    openai_provider = None
    if use_cloud and openai_key:
        try:
            openai_provider = OpenAIProvider(api_key=openai_key)
        except ImportError:
            logger.warning("OpenAI not installed.")
            
    if use_cloud and openai_provider:
        if ollama_provider:
            return FallbackProvider(primary=ollama_provider, secondary=openai_provider)
        return openai_provider
        
    if ollama_provider:
        return ollama_provider
        
    raise LLMUnavailableError("No LLM provider available.")
