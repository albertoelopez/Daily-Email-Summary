"""
Ollama Manager - Connection and model management for local LLM
"""

import ollama
from typing import Optional, Dict, Any, List
from loguru import logger
import os


class OllamaManager:
    """Manages connection and interaction with Ollama"""

    def __init__(
        self,
        host: str = "http://localhost:11434",
        model: str = "llama3.1",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ):
        self.host = host
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = None

    def check_connection(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            models = ollama.list()
            logger.info(f"✅ Connected to Ollama at {self.host}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect to Ollama: {e}")
            logger.info("Make sure Ollama is running: ollama serve")
            return False

    def list_models(self) -> List[str]:
        """List available Ollama models"""
        try:
            models = ollama.list()
            model_names = [m['name'] for m in models['models']]
            logger.info(f"Available models: {model_names}")
            return model_names
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []

    def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama library"""
        try:
            logger.info(f"Pulling model: {model_name}")
            ollama.pull(model_name)
            logger.info(f"✅ Successfully pulled {model_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to pull {model_name}: {e}")
            return False

    def ensure_model(self, model_name: Optional[str] = None) -> bool:
        """Ensure a model is available, pull if necessary"""
        model = model_name or self.model
        available_models = self.list_models()

        if not available_models:
            logger.error("No models available and unable to check")
            return False

        # Check if model exists (handle version tags)
        model_exists = any(model in m for m in available_models)

        if not model_exists:
            logger.warning(f"Model {model} not found. Pulling...")
            return self.pull_model(model)

        return True

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """Generate text using Ollama"""
        try:
            options = {
                "temperature": temperature or self.temperature,
                "num_predict": max_tokens or self.max_tokens
            }

            kwargs = {
                "model": model or self.model,
                "prompt": prompt,
                "options": options
            }

            if system_prompt:
                kwargs["system"] = system_prompt

            response = ollama.generate(**kwargs)
            return response['response']

        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> str:
        """Chat with Ollama using message history"""
        try:
            options = {
                "temperature": temperature or self.temperature,
                "num_predict": self.max_tokens
            }

            response = ollama.chat(
                model=model or self.model,
                messages=messages,
                options=options
            )

            return response['message']['content']

        except Exception as e:
            logger.error(f"Chat failed: {e}")
            raise


# Singleton instance
_ollama_manager: Optional[OllamaManager] = None


def get_ollama_manager(model: Optional[str] = None) -> OllamaManager:
    """Get the global Ollama manager instance

    Args:
        model: Optional model name to use. If None, uses env var or selected model.
    """
    global _ollama_manager

    if _ollama_manager is None:
        host = os.getenv("OLLAMA_HOST", "http://localhost:11434")

        # Use provided model, env var, or default
        if model is None:
            model = os.getenv("OLLAMA_MODEL")

            # If still None, try to load from model selector config
            if model is None:
                try:
                    import json
                    config_file = ".model_config.json"
                    if os.path.exists(config_file):
                        with open(config_file, 'r') as f:
                            config = json.load(f)
                            model = config.get('selected_model', "llama3.1")
                    else:
                        model = "llama3.1"
                except:
                    model = "llama3.1"

        _ollama_manager = OllamaManager(host=host, model=model)

        if not _ollama_manager.check_connection():
            raise ConnectionError("Cannot connect to Ollama. Is it running?")

        if not _ollama_manager.ensure_model():
            raise RuntimeError(f"Model {model} not available")

    return _ollama_manager


if __name__ == "__main__":
    # Test Ollama connection
    from dotenv import load_dotenv
    load_dotenv()

    manager = get_ollama_manager()

    print("\n=== Testing Ollama ===")
    print(f"Model: {manager.model}")
    print(f"Available models: {manager.list_models()}")

    # Test generation
    result = manager.generate("Say hello in 10 words or less:")
    print(f"\nTest generation: {result}")
