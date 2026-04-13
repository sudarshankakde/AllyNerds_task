"""provider fallback helpers."""

from typing import Optional
from dataclasses import dataclass

from llm_providers.base import LLMResponse, call_llm
from config import get_settings


@dataclass
class ProviderConfig:
    provider: str
    api_key: str
    model_name: str


def get_provider_config(provider: str) -> Optional[ProviderConfig]:
    """get provider config from env."""
    settings = get_settings()
    provider_lower = provider.lower()

    if provider_lower == "openai":
        if not settings.openai_api_key:
            return None
        return ProviderConfig("openai", settings.openai_api_key, settings.openai_model)

    if provider_lower == "claude":
        if not settings.claude_api_key:
            return None
        return ProviderConfig("claude", settings.claude_api_key, settings.claude_model)

    if provider_lower == "gemini":
        if not settings.gemini_api_key:
            return None
        return ProviderConfig("gemini", settings.gemini_api_key, settings.gemini_model)

    return None


def get_active_providers() -> list[ProviderConfig]:
    """get configured providers in order."""
    settings = get_settings()
    provider_order = [p.strip().lower() for p in settings.llm_provider_order.split(",") if p.strip()]

    providers = []
    for provider in provider_order:
        config = get_provider_config(provider)
        if config:
            providers.append(config)

    return providers


def get_best_available_provider() -> Optional[tuple[str, str, str]]:
    """pick first active provider."""
    # read active creds
    credentials = get_active_providers()
    
    if not credentials:
        return None
    
    # first one wins
    cred = credentials[0]
    return (cred.provider, cred.api_key, cred.model_name)


def call_with_fallback(
    prompt: str,
    temperature: float = 0.3,
    provider_order: Optional[list[str]] = None,
) -> Optional[LLMResponse]:
    """try providers in order until one works."""
    if provider_order is None:
        # default configured order
        credentials = get_active_providers()
        providers_to_try = [(c.provider, c.api_key, c.model_name) for c in credentials]
    else:
        # use caller order
        providers_to_try = []
        for provider in provider_order:
            cred = get_provider_config(provider)
            if cred:
                providers_to_try.append((cred.provider, cred.api_key, cred.model_name))
    
    # nothing to try
    if not providers_to_try:
        return None
    
    # try one by one
    for provider, api_key, model_name in providers_to_try:
        try:
            # provider call
            return call_llm(provider, api_key, model_name, prompt, temperature)
        except Exception as e:
            # next provider
            msg = str(e).splitlines()[0][:220]
            print(f"[WARNING] Provider {provider} failed: {msg}")
            continue
    
    # all failed
    return None
