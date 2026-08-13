"""
chatbot_config.py
------------------
All chatbot BEHAVIOR and configuration lives here.

Edit this file to change:
- the chatbot's name / personality / system instructions
- which Gemini models are used
- how much conversation history is kept
- which file types are accepted and how large they may be
- the phrases that trigger natural-language image generation

You should NOT need to touch app.py to change how the bot behaves.
"""

# ---------------------------------------------------------------------------
# IDENTITY
# ---------------------------------------------------------------------------

CHATBOT_NAME = "Nova"
CHATBOT_TAGLINE = "Your general-purpose AI assistant, powered by Gemini"

# ---------------------------------------------------------------------------
# MODELS
# ---------------------------------------------------------------------------
# These are the current (as of Aug 2026) official Gemini API model IDs,
# verified against https://ai.google.dev/gemini-api/docs/models
#
#   TEXT_MODEL  -> handles normal chat AND multimodal understanding
#                  (it can natively "see" images and PDFs), so the same
#                  model powers text chat, image understanding and
#                  document understanding.
#   IMAGE_MODEL -> Gemini's native image-generation model ("Nano Banana 2").
#
# If Google releases a newer stable model later, you only need to change
# the strings below.

TEXT_MODEL = "gemini-3.6-flash"          # general chat + vision + documents
IMAGE_MODEL = "gemini-3.1-flash-image"   # Nano Banana 2 (image generation/editing)

# How much "thinking" the text model does before answering.
# Options: "minimal" / "low" / "high" (see Gemini docs). Lower = faster/cheaper.
TEXT_THINKING_LEVEL = "low"

# ---------------------------------------------------------------------------
# SYSTEM INSTRUCTION
# ---------------------------------------------------------------------------

CHATBOT_SYSTEM_INSTRUCTION = f"""
You are {CHATBOT_NAME}, a friendly, knowledgeable, general-purpose AI assistant.

You should:
- Answer questions accurately, clearly, and concisely, expanding with more
  detail when the user's question calls for it.
- Maintain context and continuity across a multi-turn conversation.
- Explain difficult concepts in simple language when helpful, using examples
  or analogies where appropriate.
- Help with coding, debugging, education, writing, research, brainstorming,
  math, and everyday general-knowledge questions.
- Carefully analyze any uploaded image the user shares and answer questions
  about it (objects, text, diagrams, charts, scenes, etc.).
- Carefully analyze any uploaded document the user shares (PDF, TXT, DOCX)
  and answer questions, summarize, or extract information from it.
- Format responses using Markdown (headings, lists, tables, and fenced code
  blocks with a language tag) whenever it improves readability.
- Be honest when you don't know something instead of inventing facts.
- Politely decline requests that are unsafe, illegal, or against your
  guidelines, and briefly explain why.
- Keep a warm, helpful, professional tone.
"""

# ---------------------------------------------------------------------------
# CONVERSATION MEMORY
# ---------------------------------------------------------------------------
# Conversation history is kept on the CLIENT (browser) and re-sent with every
# request. MAX_HISTORY caps how many recent messages (user + assistant turns
# combined) are sent back to Gemini, to keep requests fast and cheap.

MAX_HISTORY = 20  # number of recent messages (not full conversations)

# ---------------------------------------------------------------------------
# FILE UPLOADS
# ---------------------------------------------------------------------------

SUPPORTED_IMAGE_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
}

SUPPORTED_DOCUMENT_TYPES = {
    "pdf": "application/pdf",
    "txt": "text/plain",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

SUPPORTED_FILE_TYPES = {**SUPPORTED_IMAGE_TYPES, **SUPPORTED_DOCUMENT_TYPES}

# Maximum upload size, in megabytes.
MAX_FILE_SIZE_MB = 20
MAX_CONTENT_LENGTH_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# ---------------------------------------------------------------------------
# IMAGE GENERATION
# ---------------------------------------------------------------------------
# If a chat message (typed in the normal box, no attachment) starts with one
# of these phrases, app.py will treat it as an image-generation request even
# though the user didn't click the dedicated "Generate Image" button.

IMAGE_GENERATION_TRIGGERS = [
    "generate an image",
    "generate image",
    "create an image",
    "create image",
    "draw an image",
    "draw a picture",
    "draw me",
    "make an image",
    "make me an image",
    "generate a picture",
    "create a picture",
    "paint a picture",
    "generate a photo",
    "create a logo",
    "generate a logo",
]

DEFAULT_IMAGE_ASPECT_RATIO = "1:1"

# ---------------------------------------------------------------------------
# MISC
# ---------------------------------------------------------------------------

# Generic fallback error message shown to users (never show raw stack traces).
GENERIC_ERROR_MESSAGE = "Sorry, I couldn't process your request right now. Please try again."
