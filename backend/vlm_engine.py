import os
import json
from pathlib import Path
from google import genai
from google.genai import types

# Dynamically point to the rules file in the backend folder
RULES_PATH = Path(__file__).parent / "legal_metrology_rules.json"

def load_rules() -> str:
    """Reads the JSON rules file to inject into the AI prompt."""
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return f.read()

def analyze_label_compliance(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    """
    Sends the image AND the JSON rules to the Gemini API.
    The AI acts as the inspector, evaluating the image against your dynamic rules file.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing. Please add it to your backend/.env file.")

    client = genai.Client(api_key=api_key)
    rules_json_str = load_rules()

    prompt = f"""
    You are an assistant performing a preliminary label-screening review, not a legal authority.
    Analyze the provided image of a packaged commodity using the following screening checklist:

    --- SCREENING CHECKLIST ---
    {rules_json_str}
    ----------------------

    Check every listed rule. Treat rules marked "manual_review" or conditionally applicable rules
    conservatively: use "review_required" when the image cannot establish applicability or compliance.
    Do not infer a violation solely because a conditional declaration is absent. Report only visible
    evidence and do not present this preliminary scan as a legal determination.

    Respond ONLY with a JSON object matching this exact structure:
    {{
      "extracted_data": {{
        "mrp": "Extract MRP value or null",
        "net_quantity": "Extract Net weight/volume or null",
        "manufacturer": "Extract Manufacturer/Packer name and address or null"
      }},
      "findings": [
        {{
          "rule_id": "LM-1",
          "title": "Rule title from the rules list",
          "status": "compliant", "non_compliant", or "review_required",
          "reason": "Detailed reason why it passed or failed based strictly on visual evidence",
          "matched_text": "The exact text on the label that proves compliance (or null if non-compliant)"
        }}
        // Generate one object for EVERY rule_id present in the official rules provided.
      ],
      "summary": {{
        "total_rules": <integer, total rules evaluated>,
        "compliant": <integer, count of compliant rules>,
        "non_compliant": <integer, count of non_compliant rules>,
        "review_required": <integer, count of findings requiring review>,
        "overall_status": "compliant", "non_compliant", or "needs_review"
      }}
    }}
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1
            )
        )
        return json.loads(response.text)
    except Exception as e:
        raise RuntimeError(f"Gemini API Error: {str(e)}")