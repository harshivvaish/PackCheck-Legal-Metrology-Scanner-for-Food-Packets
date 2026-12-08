"""
app.py
Flask API server for the Legal Metrology label compliance scanner.

Pipeline: image upload -> Gemini VLM extraction -> local semantic rule
matching -> JSON compliance report.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env before importing vlm_engine, since it reads GEMINI_API_KEY
# at import time.
load_dotenv(Path(__file__).parent / ".env")

from flask import Flask, jsonify, request
from flask_cors import CORS

from semantic_engine import run_semantic_analysis
from vlm_engine import extract_label_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/png": "image/png",
    "image/webp": "image/webp",
}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
CORS(app)  # For local dev; restrict origins before deploying publicly.


@app.errorhandler(413)
def handle_file_too_large(_err):
    return jsonify({"status": "error", "message": "Image is too large (10MB max)."}), 413


@app.errorhandler(404)
def handle_not_found(_err):
    return jsonify({"status": "error", "message": "Route not found."}), 404


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/analyze", methods=["POST"])
def analyze_image():
    if "file" not in request.files:
        return jsonify({"status": "error", "message": "No image file provided under field 'file'."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"status": "error", "message": "No file selected."}), 400

    mime_type = ALLOWED_MIME_TYPES.get((file.mimetype or "").lower())
    if not mime_type:
        return jsonify({
            "status": "error",
            "message": "Unsupported file type. Please upload a JPEG, PNG or WEBP image.",
        }), 400

    image_bytes = file.read()
    if not image_bytes:
        return jsonify({"status": "error", "message": "Uploaded file is empty."}), 400

    # Step 1: Gemini VLM extracts text + layout from the label photo.
    try:
        vlm_output = extract_label_data(image_bytes, mime_type=mime_type)
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        logger.exception("VLM extraction failed")
        return jsonify({"status": "error", "message": f"Label extraction failed: {exc}"}), 502

    # Step 2: local semantic engine matches extracted text against the rules.
    try:
        report = run_semantic_analysis(
            segments=vlm_output.get("semantic_segments", []),
            structured_data=vlm_output.get("structured_data", {}),
            raw_text=vlm_output.get("raw_text", ""),
        )
    except Exception as exc:
        logger.exception("Semantic analysis failed")
        return jsonify({"status": "error", "message": f"Compliance analysis failed: {exc}"}), 500
    
    return jsonify({"status": "success", "report": report})
if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.environ.get("PORT", "5000"))
    logger.info("Starting Legal Metrology Scanner API on port %d (debug=%s)", port, debug_mode)
    app.run(host="0.0.0.0", port=port, debug=debug_mode)