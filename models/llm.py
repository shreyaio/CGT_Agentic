"""
Groq API ChatGroq client provider wrapper with retry, backoff, and model fallbacks.
"""

import os
import time
from typing import List, Optional, Dict, Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from config import settings
from utils.logging_utils import get_logger

logger = get_logger("models.llm")

def is_rate_limit_or_api_error(exception: Exception) -> bool:
    """
    Filter to determine if an exception is retryable (like rate limits or standard connection glitches).
    Model unavailability (503) will be handled separately in the call method to trigger fallback.
    """
    err_str = str(exception).lower()
    # If it is a 503 (model overloaded), we fail fast in call() so the fallback chain can immediately swap models,
    # rather than waiting for tenacity to retry on the same overloaded model.
    if "503" in err_str or "overloaded" in err_str or "service unavailable" in err_str:
        return False
    return True

class GroqLLM:
    """
    Wrapper around ChatGroq supporting automated retries, rate-limit backoffs,
    and automatic model fallback switching for robust production LLM execution.
    """

    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        if not self.api_key:
            logger.warning("GROQ_API_KEY is not set. LLM calls will fail.")
        
        self.primary_model = getattr(settings, "LLM_MODEL", "llama-3.3-70b-versatile")
        self.temperature = getattr(settings, "LLM_TEMPERATURE_CODING", 0.3)
        self.max_tokens = getattr(settings, "LLM_MAX_TOKENS", 512)
        self.fallbacks = getattr(settings, "LLM_FALLBACK_MODELS", ["llama-3.1-70b-versatile", "mixtral-8x7b-32768"])

    def _get_retry_after(self, e: Exception) -> int:
        """
        Parses a rate-limit retry-after wait duration from exception response headers if available.
        """
        if hasattr(e, "response") and e.response is not None:
            headers = getattr(e.response, "headers", {})
            if "retry-after" in headers:
                try:
                    return int(headers["retry-after"])
                except ValueError:
                    pass
        return 65

    def call(self, prompt: str, system_prompt: str, temperature_override: float = None) -> Optional[str]:
        """
        Performs a single LLM invocation. Handles rate-limits and automatically switches to 
        fallback models in order if the current model returns a 503 (overloaded) error.
        """
        models_to_try = [self.primary_model] + self.fallbacks
        temp = temperature_override if temperature_override is not None else self.temperature

        for idx, current_model in enumerate(models_to_try):
            try:
                logger.info(f"Attempting LLM call using model: '{current_model}'...")
                
                # We time the call to log latency
                start_time = time.time()
                
                chat = ChatGroq(
                    model=current_model,
                    temperature=temp,
                    max_tokens=self.max_tokens,
                    api_key=self.api_key
                )

                messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=prompt)
                ]
                
                # Execute Chat
                response = chat.invoke(messages)
                
                latency_ms = int((time.time() - start_time) * 1000)

                # Extract token usage metadata from response
                metadata = getattr(response, "response_metadata", {})
                token_usage = metadata.get("token_usage", {})
                prompt_tokens = token_usage.get("prompt_tokens", len(prompt + system_prompt) // 4)
                completion_tokens = token_usage.get("completion_tokens", len(response.content) // 4)

                # Standard structured logging
                logger.info(
                    f"LLM Call Success | Model: {current_model} | Latency: {latency_ms}ms | "
                    f"Prompt Tokens: {prompt_tokens} | Completion Tokens: {completion_tokens}"
                )

                return response.content

            except Exception as e:
                err_str = str(e).lower()
                status_code = getattr(e, "status_code", None)

                # Check if it is a 429 Rate Limit error
                if "429" in err_str or status_code == 429 or "rate limit" in err_str:
                    wait_sec = self._get_retry_after(e)
                    logger.warning(f"Groq API Rate Limit (429) hit. Waiting {wait_sec} seconds before resuming...")
                    time.sleep(wait_sec)
                    # Retry on the same model by recursively calling call() or continuing
                    return self.call(prompt, system_prompt, temperature_override)

                # Check if it is a 503 Model Overloaded / Unavailable error
                if "503" in err_str or status_code == 503 or "overloaded" in err_str or "service unavailable" in err_str:
                    logger.warning(
                        f"Model '{current_model}' is currently overloaded or unavailable (503). "
                        f"Attempting fallback to next available model in chain..."
                    )
                    # If this was the last model in the list, raise the exception
                    if idx == len(models_to_try) - 1:
                        logger.error("All fallback models exhausted. Failed to complete LLM call.")
                        raise e
                    # Otherwise, continue the loop to try the next model
                    continue

                # For other errors, raise to trigger tenacity call_with_retry wrapper
                logger.error(f"Error during LLM invocation on model '{current_model}': {str(e)}")
                raise e

        return None

    def call_with_retry(self, prompt: str, system_prompt: str, temperature_override: float = None) -> Optional[str]:
        """
        Executes an LLM call wrapped with a standard tenacity retry handler (3 attempts, exponential backoff).
        """
        @retry(
            reraise=True,
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=2, min=10, max=60),
            retry=retry_if_exception(is_rate_limit_or_api_error)
        )
        def _execute_with_retry():
            return self.call(prompt, system_prompt, temperature_override)

        try:
            return _execute_with_retry()
        except Exception as final_err:
            logger.error(f"LLM Call failed completely after retries: {str(final_err)}")
            return None
