import os
from typing import List, Optional
import httpx
import json

HF_API_URL = os.getenv("HF_API_URL", "https://api-inference.huggingface.co/models")
HF_API_KEY = os.getenv("HF_API_KEY")
HF_MODEL = os.getenv("HF_MODEL", "gpt2")


def _build_prompt(guide_text: str, comments: List[str], tone: str | None = None, level: str | None = None) -> str:
    prompt = (
        "You are a helpful game guide assistant. Given the guide content and player comments, produce:\n"
        "1) A short summary (1-3 sentences)\n"
        "2) Three actionable tips for the guide author to improve the guide\n"
        "3) A suggested improved version of the guide content\n\n"
    )
    if tone:
        prompt += f"Tone: {tone}\n"
    if level:
        prompt += f"Target level: {level}\n"
    prompt += "Guide:\n" + guide_text + "\n\n"
    if comments:
        prompt += "Player comments:\n" + "\n".join(f"- {c}" for c in comments) + "\n\n"
    prompt += "Respond in JSON with keys: summary, tips (list), improved_content."
    return prompt


def call_hf_inference(prompt: str, model: Optional[str] = None, api_key: Optional[str] = None, max_tokens: int = 512) -> str:
    """Call Hugging Face inference API for text generation. Returns the generated text.
    Falls back by raising if HF_API_KEY is not configured.
    """
    model = model or HF_MODEL
    api_key = api_key or HF_API_KEY
    if not api_key:
        raise RuntimeError("HF_API_KEY not configured")

    url = f"{HF_API_URL}/{model}"
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    payload = {"inputs": prompt, "parameters": {"max_new_tokens": max_tokens, "temperature": 0.7}}

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            # HF inference often returns a list of generated texts or a dict
            if isinstance(data, list) and data:
                first = data[0]
                if isinstance(first, dict) and "generated_text" in first:
                    return first["generated_text"]
                # sometimes it's a simple string
                if isinstance(first, str):
                    return first
            if isinstance(data, dict):
                # some models return {'generated_text': '...'}
                if "generated_text" in data:
                    return data["generated_text"]
                # else try to stringify
                return json.dumps(data)
            # fallback to raw text
            return str(data)
    except httpx.HTTPError as e:
        raise


def generate_feedback_or_fallback(guide_text: str, comments: List[str], tone: str | None = None, level: str | None = None) -> dict:
    """Try to generate structured feedback using HF; if not configured, fall back to simple summary.
    Returns a dict: {summary: str, tips: [str], improved_content: str}
    """
    prompt = _build_prompt(guide_text, comments, tone=tone, level=level)
    try:
        generated = call_hf_inference(prompt)
        # Try to parse JSON from model; if not JSON, wrap into fields
        try:
            parsed = json.loads(generated)
            # Normalize fields
            summary = parsed.get("summary") if isinstance(parsed, dict) else str(parsed)
            tips = parsed.get("tips") if isinstance(parsed, dict) else []
            improved = parsed.get("improved_content") if isinstance(parsed, dict) else str(parsed)
            return {"summary": summary, "tips": tips or [], "improved_content": improved}
        except Exception:
            # If not JSON, create simple mapping: first 200 chars as summary, tips empty
            summary = generated.strip()[:200]
            improved = guide_text + "\n\n---\nAI:\n" + generated
            return {"summary": summary, "tips": [], "improved_content": improved}
    except Exception:
        # fallback: naive concatenation as before
        if comments:
            summary = "Summary of comments: " + "; ".join(comments)
            improved = guide_text + "\n\n---\nSummary of comments:\n" + "\n".join(comments)
            return {"summary": summary, "tips": [], "improved_content": improved}
        else:
            return {"summary": "", "tips": [], "improved_content": guide_text}
