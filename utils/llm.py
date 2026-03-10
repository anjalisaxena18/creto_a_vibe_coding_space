# ============================================================
# LLM UTILITIES - RESILIENT & MULTI-PROVIDER
# Supports: Google Gemini, Groq (Llama)
# Features: Multi-key rotation, Tiered fallback, Context pruning
# ============================================================
import os
import time
import asyncio
import json
import yaml
import socket
from typing import Any, List, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ============================================================
# CONFIGURATION LOADERS
# ============================================================
def load_models_config():
    """Load model mapping from yaml config."""
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "models.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f).get("models", {})

def get_api_keys(provider="google") -> List[str]:
    """Retrieve all available API keys for a provider from .env."""
    keys = []
    if provider == "google":
        # Check standard, KEY0, and numbered env vars (0-9)
        primary = os.environ.get("GOOGLE_API_KEY")
        if primary: keys.append(primary)
        
        for i in range(0, 10):
            key = os.environ.get(f"GOOGLE_API_KEY{i}")
            if key and key not in keys: 
                keys.append(key)
    elif provider == "groq":
        key = os.environ.get("GROQ_API_KEY")
        if key: keys.append(key)
    elif provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if key: keys.append(key)
    return [k for k in keys if k and len(k) > 10] # Filter empty or malformed strings

# ============================================================
# CONTEXT MANAGEMENT
# ============================================================
def prune_messages(messages: List[BaseMessage], max_chars: int = 1500000) -> List[BaseMessage]:
    """
    Emergency truncation for oversized message history.
    1.5M chars is roughly 300k-400k tokens.
    """
    total_len = sum(len(m.content) for m in messages if hasattr(m, "content"))
    if total_len < max_chars:
        return messages

    print(f"[RESIZE] Pruning prompt: {total_len} chars -> {max_chars} chars target")
    
    # Priority: Keep SystemMessage, prune older Human/AI pairs
    system_msg = [m for m in messages if isinstance(m, SystemMessage)]
    payload = [m for m in messages if not isinstance(m, SystemMessage)]
    
    # Keep the most recent messages that fit
    pruned = []
    current_size = sum(len(m.content) for m in system_msg)
    
    for m in reversed(payload):
        if current_size + len(m.content) < max_chars:
            pruned.insert(0, m)
            current_size += len(m.content)
        else:
            break
            
    return system_msg + pruned

# ============================================================
# MODEL FACTORY
# ============================================================
def get_llm(model_name: Optional[str] = None, api_key: Optional[str] = None, temperature: float = 0):
    """
    Factory to return appropriate LLM instance (Gemini or Groq).
    """
    config = load_models_config()
    
    # Resolve model name
    target_model = model_name or config.get("generator", "gemini-2.0-flash")
    
    # Determine provider
    if target_model.startswith("ollama:"):
        model = target_model.replace("ollama:", "")
        base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        print(f"[LLM] Initializing Ollama model '{model}' at {base_url}")
        return ChatOllama(
            model=model,
            base_url=base_url,
            temperature=temperature,
            num_ctx=8192,
            num_thread=8
        )
    
    if target_model.startswith("zai:"):
        model = target_model.replace("zai:", "")
        key = api_key or os.environ.get("ZAI_API_KEY")
        base_url = os.environ.get("ZAI_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
        print(f"[LLM] Initializing Z.AI model '{model}' at {base_url}")
        return ChatOpenAI(
            model=model,
            api_key=key,
            base_url=base_url,
            temperature=temperature
        )
    
    if target_model.startswith("openai:"):
        model = target_model.replace("openai:", "")
        key = api_key or os.environ.get("OPENAI_API_KEY")
        base_url = os.environ.get("OPENAI_BASE_URL") # Optional
        return ChatOpenAI(
            model=model,
            api_key=key,
            base_url=base_url,
            temperature=temperature
        )

    if "llama" in target_model.lower() or "mixtral" in target_model.lower() or "gemma2" in target_model.lower() and "google" not in target_model.lower():
        # Groq Provider
        key = api_key or os.environ.get("GROQ_API_KEY")
        if not key:
            raise ValueError("GROQ_API_KEY not found in environment.")
        
        return ChatGroq(
            model=target_model,
            api_key=key,
            temperature=temperature,
            timeout=120
        )
    else:
        # Google Provider
        keys = get_api_keys("google")
        key = api_key or (keys[0] if keys else None)
        
        if not key:
            raise ValueError("No Google API keys found in environment (GOOGLE_API_KEY or GOOGLE_API_KEY0-9).")
            
        return ChatGoogleGenerativeAI(
            model=target_model,
            google_api_key=key,
            temperature=temperature,
            timeout=120
        )

# ============================================================
# RESILIENT EXECUTION WRAPPER
# ============================================================
async def resilient_call(func, messages: List[BaseMessage], agent_name: str = "unknown", **kwargs):
    """
    A robust LLM call wrapper with 5-tier fallback strategy.
    T1: Primary API Key + Retry
    T2: API Key Rotation (Key 1 -> Key 2 -> ...)
    T3: Emergency Prompt Pruning
    T4: Model Fallback (Pro -> Flash)
    T5: Provider Fallback (Google -> Groq)
    """
    config = load_models_config()
    google_keys = get_api_keys("google")
    groq_keys = get_api_keys("groq")
    
    # Tiered Fallback Sequence
    model_sequence = [
        config.get(agent_name, "ollama:glm-5:cloud"),
        "gemini-2.5-pro",
        "zai:glm-4.7",
        "gemini-2.0-flash",
        "llama-3.3-70b-versatile",
        "ollama:qwen3.5:cloud"
    ]
    
    last_error = None
    consecutive_errors = 0
    
    for model in model_sequence:
        # Determine provider keys
        if model.startswith("ollama:"):
            provider = "ollama"
            keys_to_try = ["NO_KEY_NEEDED"]
        elif model.startswith("zai:"):
            provider = "zai"
            key = os.environ.get("ZAI_API_KEY")
            keys_to_try = [key] if key else []
        elif model.startswith("openai:"):
            provider = "openai"
            keys_to_try = get_api_keys("openai")
        else:
            provider = "google" if "gemini" in model.lower() else "groq"
            keys_to_try = google_keys if provider == "google" else groq_keys
        
        if not keys_to_try: continue
        
        for key in keys_to_try:
            key_hint = f"{key[:8]}..." if key != "NO_KEY_NEEDED" else "N/A"
            print(f"\n[LLM CALL] Agent: {agent_name} -> Model: {model} (Key: {key_hint})")
            
            try:
                # Initialize LLM
                llm = get_llm(model_name=model, api_key=key)
                pruned_messages = prune_messages(messages)
                
                # Execute
                response = await llm.ainvoke(pruned_messages, **kwargs)
                
                # Universal Content Flattener: Handle multimodal or non-string response content
                if hasattr(response, "content") and not isinstance(response.content, str):
                    content_val = response.content
                    if isinstance(content_val, list):
                        text_parts = []
                        for part in content_val:
                            if isinstance(part, dict) and "text" in part:
                                text_parts.append(part["text"])
                            elif isinstance(part, str):
                                text_parts.append(part)
                            else:
                                text_parts.append(str(part))
                        response.content = "\n".join(text_parts)
                    else:
                        response.content = str(content_val) if content_val is not None else ""
                
                # Ensure response object is standard (has .content)
                if not hasattr(response, "content"):
                    from types import SimpleNamespace
                    return SimpleNamespace(content=str(response) if response is not None else "", additional_kwargs={})
                
                return response
                
            except Exception as e:
                consecutive_errors += 1
                error_str = str(e).upper()
                last_error = e
                
                # Log the actual error for transparency
                print(f"[RELIANCE] Error with {model}: {repr(e)}")
                
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    wait_time = (2 ** consecutive_errors) + (consecutive_errors * 0.5) 
                    # Add jitter
                    import random
                    wait_time += random.uniform(0.1, 1.0)
                    print(f"[RELIANCE] Quota exceeded for {key_hint}. Waiting {wait_time:.1f}s and rotating...")
                    await asyncio.sleep(wait_time)
                    continue 

                if "GAIERROR" in error_str or "GETADDRINFO" in error_str or isinstance(e, socket.gaierror):
                    wait_time = min(consecutive_errors * 2, 10)
                    print(f"[RELIANCE] 🌐 DNS/Network issue. Waiting {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue

                if "400" in error_str and "TOKEN" in error_str:
                    print(f"[RELIANCE] Token limit reached. Pruning and retrying...")
                    messages = prune_messages(messages, max_chars=800000)
                    continue 
                    
                print(f"[RELIANCE] Falling back from {model}...")
                break # Try next model
                
    # If all tiers fail
    raise last_error

def extract_tokens(response: Any) -> int:
    """Helper to extract token usage from various provider responses."""
    try:
        # Gemini usage
        if hasattr(response, "usage_metadata"):
            return response.usage_metadata.get("total_tokens", 0)
        # Groq usage
        if hasattr(response, "response_metadata"):
            return response.response_metadata.get("token_usage", {}).get("total_tokens", 0)
    except:
        pass
    return 0
