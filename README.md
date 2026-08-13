# Nova — General-Purpose AI Chatbot (Flask + Gemini API)

A small, general-purpose AI assistant web app built with **Python, Flask, and
the Google Gemini API**. It supports normal multi-turn chat, image
understanding, document understanding (PDF / TXT / DOCX), and AI image
generation — all through a single clean chat interface.

```
Browser (HTML/CSS/JS)  →  Flask (app.py)  →  Gemini API  →  Flask  →  Browser
```

## What it does

- Normal conversational chat (coding help, explanations, writing, research, brainstorming, general knowledge)
- Multi-turn memory (recent conversation is kept in the browser and re-sent with each request)
- Image understanding — upload a `.jpg` / `.jpeg` / `.png` / `.webp` and ask about it
- Document understanding — upload a `.pdf`, `.txt`, or `.docx` and ask questions or request a summary
- AI image generation — click **🎨** or just type "generate an image of..."
- Markdown rendering (headings, lists, tables, fenced code blocks) in responses

## Models used

Configured in `chatbot_config.py` (current official Gemini API model IDs, verified against [ai.google.dev/gemini-api/docs/models](https://ai.google.dev/gemini-api/docs/models)):

| Purpose                              | Model                  |
|---------------------------------------|-------------------------|
| Chat, image understanding, documents  | `gemini-3.6-flash`      |
| Image generation ("Nano Banana 2")    | `gemini-3.1-flash-image`|

If Google ships a newer stable model later, just change these two strings — no other code needs to change.

## 1. Requirements

- Python 3.9+
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows**
```bash
venv\Scripts\activate
```

**macOS / Linux**
```bash
source venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Get a Gemini API key

1. Go to <https://aistudio.google.com/apikey>
2. Sign in with a Google account and click **Create API key**
3. Copy the key

## 5. Configure `.env`

Open the `.env` file in the project root and paste your key:

```
GEMINI_API_KEY=your_actual_key_here
```

Never commit this file or share your key — `.gitignore` already excludes it.

## 6. Run the app

```bash
python app.py
```

## 7. Open the chatbot

Visit **http://127.0.0.1:5000** in your browser.

---

## How each feature works

### Normal chatbot
Every message you send is combined with your recent conversation history (client-side, capped by `MAX_HISTORY` in `chatbot_config.py`) and sent to `gemini-3.6-flash` along with the system instruction from `chatbot_config.py`.

### Conversation memory
The browser keeps a simple list of `{role, content}` turns in a JavaScript array and sends it with every `/chat` request. The backend rebuilds this into the format Gemini's Interactions API expects and calls the model in **stateless mode**, so no database is needed.

### Image understanding
Attach an image (📎), optionally type a question, and send. The image is base64-encoded and sent to Gemini alongside your text as a native multimodal input.

### Document understanding
- **PDF** files are sent directly to Gemini, which uses native document vision (it can read tables, charts, and layout, not just raw text).
- **TXT** files are read and their text is inserted into the prompt.
- **DOCX** files have their text extracted with `python-docx` and inserted into the prompt (Gemini's document vision only "sees" PDFs natively).

### Image generation
Click **🎨**, describe the image, and send — this calls `POST /generate-image`, which uses `gemini-3.1-flash-image`. You can also just type something like *"Generate an image of a futuristic city at night"* directly in the normal chat box; the backend detects common image-generation phrases (see `IMAGE_GENERATION_TRIGGERS` in `chatbot_config.py`) and routes the request automatically. Generated images are saved to `generated_images/` and shown inline in the chat.

---

## Project structure

```text
llm_chatbot/
├── app.py                 # Flask backend — all routes & Gemini API calls
├── chatbot_config.py       # Personality, models, limits — edit this to change behavior
├── requirements.txt
├── .env                    # Your API key (not committed)
├── .gitignore
├── README.md
├── uploads/                # Temporary storage for uploaded files (auto-cleaned)
├── generated_images/       # Saved AI-generated images
└── templates/
    └── index.html          # Full frontend (HTML + CSS + JS in one file)
```

## Customizing the chatbot

Everything about how Nova *behaves* lives in `chatbot_config.py`:

- `CHATBOT_NAME` / `CHATBOT_TAGLINE` — rename the assistant
- `CHATBOT_SYSTEM_INSTRUCTION` — rewrite its personality/behavior
- `TEXT_MODEL` / `IMAGE_MODEL` — swap models
- `MAX_HISTORY` — how many recent messages are kept
- `SUPPORTED_FILE_TYPES`, `MAX_FILE_SIZE_MB` — upload rules
- `IMAGE_GENERATION_TRIGGERS` — phrases that auto-trigger image generation

You should never need to touch `app.py` just to change behavior.

## Common errors & solutions

| Message | Cause | Fix |
|---|---|---|
| `Gemini API key is not configured.` | `.env` is missing or `GEMINI_API_KEY` is empty | Add your key to `.env` and restart the server |
| `This file type is not supported.` | Uploaded a file extension outside `SUPPORTED_FILE_TYPES` | Use `.jpg/.jpeg/.png/.webp` (images) or `.pdf/.txt/.docx` (documents) |
| `The uploaded file is too large.` | File exceeds `MAX_FILE_SIZE_MB` (default 20MB) | Use a smaller file or raise the limit in `chatbot_config.py` |
| `Sorry, I couldn't process your request right now.` | Gemini API call failed (bad key, quota, network) | Check the server console logs for the underlying error, verify your API key/billing/quota in AI Studio |
| Page loads but nothing sends | Browser console shows a network/CORS error | Make sure `python app.py` is still running and you're visiting `http://127.0.0.1:5000` |

## Notes on security

- The Gemini API key only ever lives in the Flask backend (`.env` → `os.environ`) — it is never sent to the browser.
- Uploaded files are saved with randomized filenames, validated by extension, size-limited via `MAX_CONTENT_LENGTH`, and deleted immediately after being read.
- Chat responses are rendered as Markdown and sanitized with DOMPurify before being inserted into the page, to reduce XSS risk.

## Extending this project

This first version intentionally has no database, auth, or external infrastructure. Since conversation state lives entirely in the browser and all Gemini logic is isolated in `app.py`/`chatbot_config.py`, you can later add:

- Persistent chat history (e.g. SQLite or Postgres)
- User accounts / authentication
- Voice input (Gemini's Live API)
- Web search grounding (Gemini's `google_search` tool)
- Additional tools/function calling

...without needing to rewrite the existing structure.
