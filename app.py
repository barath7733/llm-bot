"""
app.py
------
Flask backend for the general-purpose Gemini chatbot.

Routes
------
GET  /                    -> renders the chat UI
POST /chat                -> handles a normal chat turn (text, optional
                              image/document attachment, optional
                              natural-language image-generation request)
POST /generate-image       -> handles an explicit "Generate Image" request
GET  /generated_images/<f> -> serves a previously generated image

All calls to the Gemini API happen here on the backend. The API key is
never sent to the browser.
"""

import base64
import io
import json
import logging
import os
import traceback
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_from_directory
from google import genai
from werkzeug.utils import secure_filename

import chatbot_config as cfg

# ---------------------------------------------------------------------------
# SETUP
# ---------------------------------------------------------------------------

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chatbot")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
GENERATED_IMAGES_DIR = os.path.join(BASE_DIR, "generated_images")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = cfg.MAX_CONTENT_LENGTH_BYTES

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

client = None
if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)
else:
    logger.warning(
        "GEMINI_API_KEY is not set. Create a .env file (see .env.example) "
        "before making requests."
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def api_key_configured():
    return client is not None


def get_extension(filename):
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def is_supported_file(filename):
    return get_extension(filename) in cfg.SUPPORTED_FILE_TYPES


def build_history_steps(history):
    """
    Convert the client-supplied history (a simple list of
    {"role": "user" | "model", "content": "..."} dicts) into the "step"
    format the Interactions API expects for stateless (client-managed)
    conversations.
    """
    steps = []
    trimmed = history[-cfg.MAX_HISTORY:] if history else []
    for turn in trimmed:
        role = turn.get("role")
        text = turn.get("content", "")
        if not text:
            continue
        if role == "user":
            steps.append(
                {"type": "user_input", "content": [{"type": "text", "text": text}]}
            )
        elif role == "model":
            steps.append(
                {
                    "type": "model_output",
                    "content": [{"type": "text", "text": text}],
                }
            )
    return steps


def read_uploaded_file(uploaded_file):
    """
    Save the uploaded file to disk (safely), read its bytes, then remove
    the temporary copy. Returns (filename, extension, raw_bytes).
    """
    filename = secure_filename(uploaded_file.filename)
    if not filename:
        raise ValueError("Invalid filename.")

    ext = get_extension(filename)
    if ext not in cfg.SUPPORTED_FILE_TYPES:
        raise ValueError("This file type is not supported.")

    # Use a random name on disk to avoid collisions / path traversal issues.
    safe_name = f"{uuid.uuid4().hex}_{filename}"
    temp_path = os.path.join(UPLOAD_DIR, safe_name)
    uploaded_file.save(temp_path)

    try:
        with open(temp_path, "rb") as f:
            raw_bytes = f.read()
    finally:
        # Always clean up the temporary file.
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return filename, ext, raw_bytes


def extract_docx_text(raw_bytes):
    """DOCX isn't natively understood by Gemini's document vision, so we
    extract its text on the backend and feed that text to the model."""
    import docx  # python-docx

    document = docx.Document(io.BytesIO(raw_bytes))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def build_file_content_part(filename, ext, raw_bytes, user_message):
    """
    Returns (content_parts, note) where content_parts is a list of extra
    "input" parts to attach to the current turn, and note is a short string
    describing the attachment for the model/UI (used for images/documents).
    """
    mime_type = cfg.SUPPORTED_FILE_TYPES[ext]

    if ext in cfg.SUPPORTED_IMAGE_TYPES:
        part = {
            "type": "image",
            "data": base64.b64encode(raw_bytes).decode("utf-8"),
            "mime_type": mime_type,
        }
        return [part], f"[Attached image: {filename}]"

    if ext == "pdf":
        part = {
            "type": "document",
            "data": base64.b64encode(raw_bytes).decode("utf-8"),
            "mime_type": mime_type,
        }
        return [part], f"[Attached document: {filename}]"

    if ext == "txt":
        try:
            text = raw_bytes.decode("utf-8", errors="replace")
        except Exception:
            text = ""
        extra_text = f"\n\n--- Content of uploaded file '{filename}' ---\n{text}"
        return [], extra_text  # folded into the text prompt by the caller

    if ext == "docx":
        text = extract_docx_text(raw_bytes)
        extra_text = f"\n\n--- Content of uploaded file '{filename}' ---\n{text}"
        return [], extra_text

    raise ValueError("This file type is not supported.")


def looks_like_image_generation_request(message):
    lowered = message.strip().lower()
    # Substring match (not just startswith) so phrasing like "can you generate
    # an image of a dog" or "please draw me a sunset" is still detected.
    return any(trigger in lowered for trigger in cfg.IMAGE_GENERATION_TRIGGERS)


def generate_image(prompt, aspect_ratio=None):
    """Calls the Gemini image-generation model and saves the result to
    generated_images/. Returns (image_url, caption_text)."""
    interaction = client.interactions.create(
        model=cfg.IMAGE_MODEL,
        input=prompt,
        response_format={
            "type": "image",
            "aspect_ratio": aspect_ratio or cfg.DEFAULT_IMAGE_ASPECT_RATIO,
        },
    )

    if not getattr(interaction, "output_image", None):
        # The model responded but produced no image — usually a safety
        # refusal. Surface whatever text it *did* return so it's clear why.
        refusal_text = getattr(interaction, "output_text", None)
        logger.warning("Image generation returned no image. Model said: %s", refusal_text)
        raise RuntimeError(
            refusal_text or "The model declined to generate an image for that prompt."
        )

    image_bytes = base64.b64decode(interaction.output_image.data)
    out_filename = f"{uuid.uuid4().hex}.png"
    out_path = os.path.join(GENERATED_IMAGES_DIR, out_filename)
    with open(out_path, "wb") as f:
        f.write(image_bytes)

    caption = getattr(interaction, "output_text", None) or "Here's your generated image."
    return f"/generated_images/{out_filename}", caption


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template(
        "index.html",
        chatbot_name=cfg.CHATBOT_NAME,
        chatbot_tagline=cfg.CHATBOT_TAGLINE,
        supported_extensions=list(cfg.SUPPORTED_FILE_TYPES.keys()),
        max_file_size_mb=cfg.MAX_FILE_SIZE_MB,
    )


@app.route("/chat", methods=["POST"])
def chat():
    if not api_key_configured():
        return jsonify({"error": "Gemini API key is not configured."}), 500

    try:
        message = (request.form.get("message") or "").strip()
        history_raw = request.form.get("history") or "[]"
        try:
            history = json.loads(history_raw)
        except json.JSONDecodeError:
            history = []

        uploaded_file = request.files.get("file")

        # --- Handle an uploaded file, if any ---------------------------------
        extra_input_parts = []
        extra_text = ""
        if uploaded_file and uploaded_file.filename:
            if not is_supported_file(uploaded_file.filename):
                return jsonify({"error": "This file type is not supported."}), 400
            try:
                filename, ext, raw_bytes = read_uploaded_file(uploaded_file)
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400

            parts, note = build_file_content_part(filename, ext, raw_bytes, message)
            if parts:
                extra_input_parts = parts
            else:
                extra_text = note

        if not message and not extra_input_parts and not extra_text:
            return jsonify({"error": "Please type a message or attach a file."}), 400

        # --- Natural-language image generation (no attachment) ---------------
        if not uploaded_file and message and looks_like_image_generation_request(message):
            try:
                image_url, caption = generate_image(message)
            except RuntimeError as exc:
                # A clean, known reason (e.g. safety refusal) — safe to show.
                return jsonify({"error": str(exc)}), 502
            except Exception:
                logger.error("Image generation failed:\n%s", traceback.format_exc())
                return jsonify({"error": cfg.GENERIC_ERROR_MESSAGE}), 500
            return jsonify({"type": "image", "reply": caption, "image_url": image_url})

        # --- Normal text / multimodal chat turn -------------------------------
        full_message = (message + extra_text) if extra_text else message
        current_turn_content = [{"type": "text", "text": full_message or "Please describe this file."}]
        current_turn_content.extend(extra_input_parts)

        steps = build_history_steps(history)
        steps.append({"type": "user_input", "content": current_turn_content})

        interaction = client.interactions.create(
            model=cfg.TEXT_MODEL,
            system_instruction=cfg.CHATBOT_SYSTEM_INSTRUCTION,
            input=steps,
            store=False,
            generation_config={"thinking_level": cfg.TEXT_THINKING_LEVEL},
        )

        reply_text = interaction.output_text or "I'm not sure how to respond to that."
        return jsonify({"type": "text", "reply": reply_text})

    except Exception:
        logger.error("Unhandled error in /chat:\n%s", traceback.format_exc())
        return jsonify({"error": cfg.GENERIC_ERROR_MESSAGE}), 500


@app.route("/generate-image", methods=["POST"])
def generate_image_route():
    if not api_key_configured():
        return jsonify({"error": "Gemini API key is not configured."}), 500

    try:
        data = request.get_json(silent=True) or {}
        prompt = (data.get("prompt") or "").strip()
        aspect_ratio = data.get("aspect_ratio")

        if not prompt:
            return jsonify({"error": "Please describe the image you want to generate."}), 400

        image_url, caption = generate_image(prompt, aspect_ratio)
        return jsonify({"type": "image", "reply": caption, "image_url": image_url})

    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502
    except Exception:
        logger.error("Unhandled error in /generate-image:\n%s", traceback.format_exc())
        return jsonify({"error": cfg.GENERIC_ERROR_MESSAGE}), 500


@app.route("/generated_images/<path:filename>")
def serve_generated_image(filename):
    safe_name = secure_filename(filename)
    return send_from_directory(GENERATED_IMAGES_DIR, safe_name)


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "The uploaded file is too large."}), 413


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
