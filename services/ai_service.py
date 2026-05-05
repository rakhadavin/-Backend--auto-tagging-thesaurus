import os
import json
import re
from anthropic import Anthropic
from models.schemas import CategoryResult, AlternativeCategory, MatchMethod
from services.thesaurus_service import thesaurus_service
from utils.logger import get_logger
from google import genai
from dotenv import load_dotenv

load_dotenv()
logger = get_logger(__name__)

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))


CONFIDENCE_THRESHOLD_EXACT = 85.0  # Thesaurus with 3+ hits → skip AI
CONFIDENCE_PER_HIT = 20.0          # Each thesaurus hit adds this much confidence


def _thesaurus_only_result(
    entry, hits: int, confidence_threshold: float
) -> CategoryResult:
    confidence = min(95.0, hits * CONFIDENCE_PER_HIT + 40.0)
    return CategoryResult(
        category=entry.canonical,
        confidence=confidence,
        method=MatchMethod.exact_thesaurus,
        reasoning=f"Matched {hits} synonym(s) from thesaurus for category '{entry.canonical}'.",
        alternatives=[],
        flag_for_review=confidence < confidence_threshold,
        thesaurus_hits=hits,
    )


def _build_prompt(text: str, thesaurus_hint: str | None) -> str:
    thesaurus_context = "\n".join(
        f'- "{e.canonical}": {", ".join(e.synonyms[:8])}'
        for e in thesaurus_service.get_all()
    )

    hint_section = (
        f"\nThesaurus pre-match hint: {thesaurus_hint}\n"
        if thesaurus_hint else ""
    )

    return f"""You are a precise document categorization engine. Analyze the document and assign the single best canonical category.

CANONICAL CATEGORIES (with example synonyms):
{thesaurus_context}
{hint_section}
DOCUMENT:
{text[:3000]}

Rules:
- Choose ONLY from the canonical category names listed above
- If no category fits well, use "Uncategorized"
- Be decisive — pick the strongest match

Respond ONLY with valid JSON (no markdown, no explanation outside JSON):
{{
  "category": "<canonical name or Uncategorized>",
  "confidence": <integer 0-100>,
  "method": "<exact_thesaurus | semantic_ai | combined>",
  "reasoning": "<1-2 sentences explaining the choice>",
  "alternatives": [
    {{"category": "<name>", "score": <integer 0-100>}},
    {{"category": "<name>", "score": <integer 0-100>}}
  ],
  "flag_for_review": <true or false>
}}"""


def categorize_document(prompt: str) -> str:
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt,  # ← your dynamic prompt goes here
    )
    return response.text


def categorize_text(text: str, confidence_threshold: float = 60.0) -> CategoryResult:
    """
    Main categorization function.
    1. Run thesaurus keyword scan
    2. If strong thesaurus match → return directly (fast path)
    3. Otherwise → call Claude AI with thesaurus context
    """
    # Step 1: thesaurus scan
    matches = thesaurus_service.find_matches(text)
    top_match = matches[0] if matches else None
    top_hits = top_match[1] if top_match else 0
    top_entry = top_match[0] if top_match else None

    # Step 2: fast path — strong thesaurus match
    if top_hits >= 3:
        logger.info(f"Fast path: thesaurus match '{top_entry.canonical}' with {top_hits} hits")
        return _thesaurus_only_result(top_entry, top_hits, confidence_threshold)

    # Step 3: AI scoring
    hint = f"'{top_entry.canonical}' ({top_hits} keyword hits)" if top_entry else None
    prompt = _build_prompt(text, hint)

    logger.info("Calling Claude API for categorization...")
    try:
        response = model.generate_content(prompt)
        raw = response.text.strip()
        raw = re.sub(r"^```json\s*|^```\s*|```$", "", raw, flags=re.MULTILINE).strip()
        data = json.loads(raw)
            

        result = CategoryResult(
            category=data.get("category", "Uncategorized"),
            confidence=float(data.get("confidence", 0)),
            method=MatchMethod(data.get("method", "semantic_ai")),
            reasoning=data.get("reasoning", ""),
            alternatives=[
                AlternativeCategory(**a)
                for a in data.get("alternatives", [])[:3]
            ],
            flag_for_review=data.get("flag_for_review", False) or
                            float(data.get("confidence", 0)) < confidence_threshold,
            thesaurus_hits=top_hits,
        )
        logger.info(f"AI result: '{result.category}' ({result.confidence}% confidence)")
        return result

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse AI JSON response: {e}")
        # Fallback to thesaurus if available
        if top_entry:
            return _thesaurus_only_result(top_entry, top_hits, confidence_threshold)
        return CategoryResult(
            category="Uncategorized",
            confidence=0.0,
            method=MatchMethod.unmatched,
            reasoning="AI response could not be parsed and no thesaurus match found.",
            flag_for_review=True,
        )
    except Exception as e:
        logger.error(f"AI categorization failed: {e}")
        if top_entry:
            return _thesaurus_only_result(top_entry, top_hits, confidence_threshold)
        raise
