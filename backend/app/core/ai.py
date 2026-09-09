import os
import json
import time
from typing import Optional, Any
from google import genai
from google.genai import types
from app.core.config import config


def _strip_additional_properties(schema: Any) -> Any:
    """
    Recursively remove 'additionalProperties' from a JSON schema dict.
    Gemini Developer API rejects schemas that contain additionalProperties.
    """
    if isinstance(schema, dict):
        return {
            k: _strip_additional_properties(v)
            for k, v in schema.items()
            if k != "additionalProperties"
        }
    elif isinstance(schema, list):
        return [_strip_additional_properties(item) for item in schema]
    return schema


def _pydantic_to_gemini_schema(pydantic_class) -> dict:
    """
    Convert a Pydantic model to a Gemini-compatible JSON schema.
    Strips 'additionalProperties' which Gemini Developer API rejects.
    Also fixes 'title' fields and removes unsupported keywords.

    UNSUPPORTED_KEYWORDS in Gemini Dev API:
      additionalProperties, $defs, $schema, $id, default (on nested objects)
    """
    raw = pydantic_class.model_json_schema()

    # Resolve $defs inline (Gemini doesn't support $ref)
    defs = raw.pop("$defs", {})

    def resolve_refs(obj: Any) -> Any:
        if isinstance(obj, dict):
            if "$ref" in obj:
                ref_key = obj["$ref"].split("/")[-1]
                return resolve_refs(defs.get(ref_key, obj))
            return {k: resolve_refs(v) for k, v in obj.items() if k not in ("$schema", "$id", "title", "additionalProperties")}
        elif isinstance(obj, list):
            return [resolve_refs(item) for item in obj]
        return obj

    resolved = resolve_refs(raw)
    return resolved


class GeminiClient:
    """
    Gemini AI client with primary/fallback key and model support.
    Uses prompt-guided JSON output (no response_schema) to stay compatible
    with the Gemini Developer API (non-Enterprise).
    Never logs or exposes API keys.
    """

    def __init__(self):
        if not config.GEMINI_PRIMARY_API_KEY:
            raise ValueError("GEMINI_PRIMARY_API_KEY is not set in the environment.")

        self.primary_model = config.GEMINI_PRIMARY_MODEL
        self.fallback_model = config.GEMINI_FALLBACK_MODEL

        self._primary_client = genai.Client(api_key=config.GEMINI_PRIMARY_API_KEY)
        self._fallback_client = (
            genai.Client(api_key=config.GEMINI_FALLBACK_API_KEY)
            if config.GEMINI_FALLBACK_API_KEY
            else None
        )

    def _make_config(
        self,
        system_instruction: Optional[str] = None,
        temperature: float = 0.3,
        use_json: bool = False,
    ) -> types.GenerateContentConfig:
        """Build GenerateContentConfig WITHOUT response_schema (not supported in Dev API)."""
        kwargs: dict = {"temperature": temperature}
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        if use_json:
            # Request JSON output without a strict schema — Gemini Dev API compatible
            kwargs["response_mime_type"] = "application/json"
        return types.GenerateContentConfig(**kwargs)

    def generate_content(
        self,
        prompt: Any,
        system_instruction: Optional[str] = None,
        json_schema=None,
        temperature: float = 0.3,
    ) -> str:
        """
        Generate content. Falls back to secondary model on failure.
        When json_schema is provided, adds schema guidance to the prompt
        instead of using response_schema (which requires Enterprise API).
        Returns raw text — caller parses JSON if needed.
        """
        # Augment prompt with schema guidance if needed
        final_prompt = prompt
        if json_schema is not None:
            try:
                schema_dict = _pydantic_to_gemini_schema(json_schema)
                schema_hint = json.dumps(schema_dict, indent=2)
                schema_guidance = (
                    f"\n\nIMPORTANT: Your response MUST be valid JSON only. "
                    f"No markdown, no code blocks, no explanation. "
                    f"Follow this JSON schema exactly:\n{schema_hint}\n"
                    f"Return only the JSON object."
                )
                if isinstance(prompt, str):
                    final_prompt = prompt + schema_guidance
                elif isinstance(prompt, list):
                    final_prompt = prompt + [schema_guidance]
            except Exception:
                pass  # If schema extraction fails, proceed without it

        use_json = json_schema is not None
        cfg = self._make_config(system_instruction, temperature, use_json)

        primary_err = None

        # Try primary
        try:
            response = self._primary_client.models.generate_content(
                model=self.primary_model,
                contents=final_prompt,
                config=cfg,
            )
            return response.text
        except Exception as e:
            primary_err = e
            print(f"[GeminiClient] Primary model failed ({self.primary_model}): {e}")

        # Fallback to same-key fallback model first (save quota)
        try:
            cfg_fallback = self._make_config(system_instruction, temperature, use_json)
            response = self._primary_client.models.generate_content(
                model=self.fallback_model,
                contents=final_prompt,
                config=cfg_fallback,
            )
            print(f"[GeminiClient] Using fallback model ({self.fallback_model})")
            return response.text
        except Exception as fallback_model_err:
            print(f"[GeminiClient] Fallback model failed ({self.fallback_model}): {fallback_model_err}")

        # Try secondary API key + fallback model
        if self._fallback_client:
            try:
                cfg_fallback2 = self._make_config(system_instruction, temperature, use_json)
                response = self._fallback_client.models.generate_content(
                    model=self.fallback_model,
                    contents=final_prompt,
                    config=cfg_fallback2,
                )
                print(f"[GeminiClient] Using secondary API key with {self.fallback_model}")
                return response.text
            except Exception as secondary_err:
                raise RuntimeError(
                    f"All Gemini attempts failed. "
                    f"Primary ({self.primary_model}): {primary_err}. "
                    f"Secondary key ({self.fallback_model}): {secondary_err}"
                )

        raise RuntimeError(
            f"Gemini primary model failed and no fallback configured: {primary_err}"
        )

    async def generate_content_async(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        json_schema=None,
        temperature: float = 0.3,
    ) -> str:
        """Async wrapper around the synchronous generate_content."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate_content(prompt, system_instruction, json_schema, temperature),
        )


# Singleton — imported by all agents
gemini_client = GeminiClient()
