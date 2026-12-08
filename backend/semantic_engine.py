import json
import re
from pathlib import Path
from sentence_transformers import SentenceTransformer, util

print("Loading local Mini-LM for semantic analysis...")
model = SentenceTransformer("all-MiniLM-L6-v2")

RULES_PATH = Path(__file__).parent / "legal_metrology_rules.json"
SIMILARITY_THRESHOLD = 0.45

def load_rulebook():
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def _normalise_text(segments, structured_data):
    values = [str(segment).strip() for segment in segments if str(segment).strip()]
    values.extend(str(value).strip() for value in structured_data.values() if value)
    return values, " ".join(values)

def _contains_any(text, patterns):
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)

def _rule_match(rule, text, structured_data):
    if rule.get("check_type") == "manual_review" or rule.get("applicability") == "manual_review":
        return "review_required", rule.get(
            "review_note",
            "This requirement needs visual or legal review and cannot be verified from extracted text alone.",
        )

    field_value = structured_data.get(rule.get("structured_field"))
    patterns = rule.get("patterns", [])
    matched = bool(field_value and str(field_value).strip()) or _contains_any(text, patterns)
    if matched:
        return "compliant", "Relevant declaration found"
    if rule.get("applicability") == "conditional":
        return "review_required", "Confirm whether this conditional requirement applies to the package."
    return "non_compliant", "Required declaration not found"

# Pre-embed rules at startup to save time during requests
rulebook = load_rulebook()
rules_db = rulebook["rules"]
rule_embeddings = model.encode(
    [f"{r.get('title', '')} {r.get('description', '')}" for r in rules_db], 
    convert_to_tensor=True
)

def run_semantic_analysis(segments, structured_data, raw_text=""):
    structured_data = structured_data if isinstance(structured_data, dict) else {}
    segments = segments if isinstance(segments, list) else []
    if raw_text:
        segments = [*segments, raw_text]
    text_segments, full_text = _normalise_text(segments, structured_data)

    segment_embeddings = model.encode(text_segments, convert_to_tensor=True) if text_segments else None
    findings = []
    compliant_count = non_compliant_count = review_count = 0

    for idx, rule in enumerate(rules_db):
        status, match_reason = _rule_match(rule, full_text, structured_data)
        best_segment = ""
        if status == "compliant" and segment_embeddings is not None:
            rule_emb = rule_embeddings[idx]
            scores = util.cos_sim(rule_emb, segment_embeddings)[0]
            best_idx = int(scores.argmax())
            best_segment = text_segments[best_idx]
            compliant_count += 1
            reason = f"{match_reason}: '{best_segment}'" if best_segment else match_reason
        elif status == "compliant":
            compliant_count += 1
            reason = match_reason
        elif status == "review_required":
            review_count += 1
            reason = match_reason
        else:
            non_compliant_count += 1
            reason = match_reason

        findings.append({
            "rule_id": rule["rule_id"],
            "rule_number": rule.get("rule_number"),
            "title": rule["title"],
            "severity": rule.get("severity"),
            "status": status,
            "reason": reason,
            "matched_text": best_segment if status == "compliant" else None
        })

    return {
        "extracted_data": structured_data,
        "findings": findings,
        "scope_note": rulebook.get("scope_note", ""),
        "summary": {
            "total_rules": len(rules_db),
            "compliant": compliant_count,
            "non_compliant": non_compliant_count,
            "review_required": review_count,
            "overall_status": (
                "non_compliant" if non_compliant_count else
                "needs_review" if review_count else
                "compliant"
            )
        }
    }