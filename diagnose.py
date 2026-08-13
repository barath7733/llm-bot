"""
diagnose.py
-----------
Standalone diagnostic script — run this directly to find out EXACTLY why
image generation isn't working, separate from the Flask app.

Usage:
    python diagnose.py

Put this file in the same folder as your .env file (the project root).
"""

import os
import sys

print("=" * 70)
print("GEMINI CHATBOT DIAGNOSTIC")
print("=" * 70)

# ---------------------------------------------------------------------
# Step 1: Check the .env file / API key is loaded
# ---------------------------------------------------------------------
print("\n[1/4] Checking .env and API key...")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("FAIL: python-dotenv is not installed. Run: pip install python-dotenv")
    sys.exit(1)

api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("FAIL: GEMINI_API_KEY is not set.")
    print("       -> Open your .env file and make sure it has a line like:")
    print("          GEMINI_API_KEY=AIzaSy...........................")
    print("       -> Make sure diagnose.py is in the SAME folder as .env")
    sys.exit(1)

if api_key.strip() in ("your_api_key_here", ""):
    print("FAIL: GEMINI_API_KEY is still the placeholder value.")
    print("       -> Get a real key from https://aistudio.google.com/apikey")
    print("       -> Paste it into .env, replacing 'your_api_key_here'")
    sys.exit(1)

print(f"OK: Found an API key ({api_key[:6]}...{api_key[-4:]}, length={len(api_key)})")

# ---------------------------------------------------------------------
# Step 2: Check the google-genai SDK is installed and up to date enough
# ---------------------------------------------------------------------
print("\n[2/4] Checking google-genai SDK...")

try:
    from google import genai
    import google.genai as genai_module
    version = getattr(genai_module, "__version__", "unknown")
    print(f"OK: google-genai is installed (version: {version})")
except ImportError:
    print("FAIL: google-genai is not installed. Run: pip install google-genai")
    sys.exit(1)

client = genai.Client(api_key=api_key)

if not hasattr(client, "interactions"):
    print("FAIL: Your installed google-genai version does not have the")
    print("      Interactions API (client.interactions).")
    print("       -> Run: pip install --upgrade google-genai")
    sys.exit(1)

print("OK: client.interactions is available")

# ---------------------------------------------------------------------
# Step 3: Try a simple TEXT request first (isolates auth/network issues
#          from image-specific issues)
# ---------------------------------------------------------------------
print("\n[3/4] Testing basic text generation (gemini-3.6-flash)...")

try:
    interaction = client.interactions.create(
        model="gemini-3.6-flash",
        input="Reply with exactly the word: OK",
    )
    print(f"OK: Text model responded: {interaction.output_text!r}")
except Exception as e:
    print(f"FAIL: Text generation failed with this error:\n")
    print(f"    {type(e).__name__}: {e}\n")
    print("This means the problem is your API key / account / network,")
    print("not image generation specifically. Common causes:")
    print("  - Invalid or revoked API key")
    print("  - No billing / quota exceeded on your Google AI Studio project")
    print("  - No internet access from this machine")
    sys.exit(1)

# ---------------------------------------------------------------------
# Step 4: Try image generation specifically
# ---------------------------------------------------------------------
print("\n[4/4] Testing image generation (gemini-3.1-flash-image)...")

try:
    interaction = client.interactions.create(
        model="gemini-3.1-flash-image",
        input="A simple red apple on a plain white background",
        response_format={"type": "image", "aspect_ratio": "1:1"},
    )

    if interaction.output_image:
        import base64
        image_bytes = base64.b64decode(interaction.output_image.data)
        with open("diagnose_test_image.png", "wb") as f:
            f.write(image_bytes)
        print("SUCCESS: Image was generated and saved as diagnose_test_image.png")
        print("\nYour API key and setup CAN generate images. If your chatbot")
        print("still isn't showing images, the bug is in app.py / index.html,")
        print("not your Gemini account — send me this full output.")
    else:
        print("FAIL: The model responded but did NOT return an image.")
        print(f"      Model said instead: {interaction.output_text!r}")
        print("\nThis usually means:")
        print("  - The prompt was blocked by a safety filter (unlikely for")
        print("    this test prompt, but possible)")
        print("  - Your API key/project does not have image generation enabled")

except Exception as e:
    print(f"FAIL: Image generation failed with this error:\n")
    print(f"    {type(e).__name__}: {e}\n")
    print("Common causes for THIS specific failure:")
    print("  - Your Google AI Studio project doesn't have image generation")
    print("    access/billing enabled (text works, images need it separately)")
    print("  - The model name gemini-3.1-flash-image isn't available in your region")
    print("  - Rate limit / quota specifically on image generation")

print("\n" + "=" * 70)
print("Copy this ENTIRE output and send it back for an exact fix.")
print("=" * 70)
