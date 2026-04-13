"""llm provider calls."""

from dataclasses import dataclass
import warnings
from typing import Optional


@dataclass
class LLMResponse:
    """normalized response object."""
    
    content: str
    model: str
    provider: str
    usage_tokens: Optional[int] = None


def call_openai(api_key: str, model: str, prompt: str, temperature: float = 0.3) -> LLMResponse:
    """call openai once."""
    try:
        from openai import OpenAI as OpenAIClient
    except ImportError:
        raise ImportError("openai library not installed. Install with: pip install openai")

    # make client
    client = OpenAIClient(api_key=api_key)
    
    # request completion
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    
    # pull text
    content = response.choices[0].message.content or ""
    
    # return normalized format
    return LLMResponse(
        content=content,
        model=model,
        provider="openai",
        usage_tokens=response.usage.total_tokens if response.usage else None,
    )


def call_claude(api_key: str, model: str, prompt: str, temperature: float = 0.3) -> LLMResponse:
    """call claude once."""
    # check import
    try:
        from anthropic import Anthropic as AnthropicClient
    except ImportError:
        raise ImportError("anthropic library not installed. Install with: pip install anthropic")
    
    # make client
    client = AnthropicClient(api_key=api_key)
    
    # request response
    response = client.messages.create(
        model=model,
        temperature=temperature,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    
    # pull text
    content = response.content[0].text if response.content else ""
    
    # normalized return
    return LLMResponse(
        content=content,
        model=model,
        provider="claude",
        usage_tokens=response.usage.input_tokens + response.usage.output_tokens if response.usage else None,
    )


def call_gemini(api_key: str, model: str, prompt: str, temperature: float = 0.3) -> LLMResponse:
    """call gemini once."""
    # lazy import to keep startup clean-ish
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        warnings.simplefilter("ignore", UserWarning)
        warnings.simplefilter("ignore", DeprecationWarning)
        try:
            import google.generativeai as genai
        except ImportError:
            genai = None

    # check import result
    if not genai:
        raise ImportError("google-generativeai library not installed. Install with: pip install google-generativeai")
    
    # setup api key
    genai.configure(api_key=api_key)
    
    # make model client
    model_obj = genai.GenerativeModel(model)
    
    # generate
    response = model_obj.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=temperature,
            top_k=40,
            top_p=0.95,
            max_output_tokens=2048,
        ),
    )
    
    # get text
    content = response.text if response.text else ""
    
    # normalized return
    return LLMResponse(
        content=content,
        model=model,
        provider="gemini",
    )


def call_llm(provider: str, api_key: str, model: str, prompt: str, temperature: float = 0.3) -> LLMResponse:
    """route call to selected provider."""
    # normalize provider name
    provider = provider.lower()
    
    # route
    if provider == "openai":
        return call_openai(api_key, model, prompt, temperature)
    elif provider == "claude":
        return call_claude(api_key, model, prompt, temperature)
    elif provider == "gemini":
        return call_gemini(api_key, model, prompt, temperature)
    else:
        # unknown provider
        raise ValueError(f"Unknown provider: {provider}. Supported: openai, claude, gemini")
