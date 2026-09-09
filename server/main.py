import sys
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import base64
import json
import os
from datetime import datetime
from fastapi import FastAPI, HTTPException, Security, Header, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from google import genai
from google.genai import types

from dotenv import load_dotenv

# Load environment variables from .env
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=env_path)
load_dotenv()  # also load root / cwd .env if available

app = FastAPI(title="Privacy Vision Agent Server")

# Allow CORS for the browser extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
if not GEMINI_API_KEY:
    print("[WARNING] GEMINI_API_KEY is not set in environment or .env file!")
MODEL_NAME = "gemini-3.5-flash-lite"

# Initialize Gemini Client
client = genai.Client(api_key=GEMINI_API_KEY)

# Optional Server API Key to protect public cloud deployment
SERVER_API_KEY = os.environ.get("SERVER_API_KEY", "").strip()
if SERVER_API_KEY:
    print("[SECURITY] SERVER_API_KEY is active. Endpoints require valid X-API-Key header.")
else:
    print("[SECURITY] SERVER_API_KEY is not set. Endpoints are publicly accessible.")

def verify_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")):
    """
    Verifies that the request contains the valid X-API-Key header if SERVER_API_KEY is configured.
    If SERVER_API_KEY is empty or not set, authentication is bypassed.
    """
    if SERVER_API_KEY:
        if not x_api_key or x_api_key != SERVER_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized: Invalid or missing X-API-Key header"
            )

# Directory to store images received from client
RECEIVED_IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "received_images")
os.makedirs(RECEIVED_IMAGES_DIR, exist_ok=True)

def save_client_image(image_bytes: bytes, mime_type: str, prefix: str = "client") -> str:
    """
    Saves image sent from client to the server's received_images directory.
    Returns the absolute path to the saved file.
    """
    ext = "png"
    if "jpeg" in mime_type:
        ext = "jpg"
    elif "webp" in mime_type:
        ext = "webp"
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{prefix}_{timestamp}.{ext}"
    filepath = os.path.join(RECEIVED_IMAGES_DIR, filename)
    
    with open(filepath, "wb") as f:
        f.write(image_bytes)
        
    print(f"[IMAGE STORED] Saved client image to: {filepath} ({len(image_bytes)} bytes)")
    return filepath

class AnalyzeRequest(BaseModel):
    image: str
    dom: str
    url: str
    available_keys: Optional[List[str]] = []
    instructions: Optional[str] = None

class SummarizeRequest(BaseModel):
    image: str
    dom: str
    url: str
    query: Optional[str] = None
    instructions: Optional[str] = None

@app.get("/")
def read_root():
    return {
        "status": "online",
        "model": MODEL_NAME
    }

@app.post("/analyze")
async def analyze_screen(data: AnalyzeRequest, _auth: None = Security(verify_api_key)):
    """
    Receives the anonymized screenshot, sanitized DOM, and available vault keys from the client.
    Sends both to Gemini 3.5 Flash-Lite with strict semantic matching rules to prevent cross-field errors.
    """
    print("\n==================== [REQUEST RECEIVED] ====================")
    print(f"Target URL: {data.url}")
    print(f"DOM Snippet Length: {len(data.dom)} chars")
    print(f"Available Vault Keys from Client: {data.available_keys}")

    try:
        # Extract base64 image data
        if "," in data.image:
            header, base64_str = data.image.split(",", 1)
            mime_type = "image/png"
            if "image/jpeg" in header:
                mime_type = "image/jpeg"
            elif "image/webp" in header:
                mime_type = "image/webp"
        else:
            base64_str = data.image
            mime_type = "image/png"

        image_bytes = base64.b64decode(base64_str)
        saved_file_path = save_client_image(image_bytes, mime_type, prefix="analyze")
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)

        vault_keys_list = data.available_keys if data.available_keys else [
            "user_name", "user_email", "user_phone", "user_address", "user_title", "user_dob", "user_age"
        ]

        prompt = f"""
You are an intelligent, privacy-preserving browser automation assistant.
You are inspecting a webpage screenshot that has been sanitized locally by the browser (sensitive personal details/faces masked with black boxes).
Below is the sanitized DOM structure of the page:

=== SANITIZED DOM ===
{data.dom}
=== END DOM ===

Current page URL: {data.url}

The user has the following data attributes available in their local private vault:
{json.dumps(vault_keys_list)}

CRITICAL ACCURACY RULES FOR MATCHING FIELDS:
1. ONLY match a field to a data_type if there is a CLEAR, DIRECT semantic match with one of the available keys!
2. STRICT NEGATIVE CONSTRAINTS (DO NOT VIOLATE):
   - NEVER fill 'address', 'street', 'city', 'state', or 'zip code' with 'user_name'! Only match them if an address/location key exists in the available keys.
   - NEVER fill 'title', 'salutation', 'prefix', 'honorific', or 'job title' with 'user_name'! Only match if a title/role key exists.
   - NEVER fill 'fax', 'work phone', or secondary numbers with 'user_phone' unless explicitly requested as fax/secondary.
   - NEVER touch or fill password, PIN, OTP, security code, or credential fields unless an explicit matching key exists in the user vault.
   - NEVER guess or duplicate data across unrelated fields.
3. If an input field does NOT have a genuine match in the user's available keys list, SKIP IT (do not generate a fill action for it). Leave it blank rather than filling incorrect data!
4. For all fields that HAVE an exact or close semantic match in the available keys list, generate a "fill" action.
5. If there is a visible submit, login, sign-in, sign-up, register, continue, or proceed button, add a "click" action at the end of the list so the button accepts and submits all form content directly from the original DOM.

Return JSON with this EXACT structure:
{{
  "actions": [
    {{
      "action": "fill",
      "selector": "precise CSS selector (e.g. #email, input[name='address'], input[type='tel'])",
      "data_type": "exact key from available keys list",
      "reasoning": "brief justification for matching this specific field"
    }},
    ...
    {{
      "action": "click",
      "selector": "CSS selector for the submit button",
      "data_type": null,
      "reasoning": "Submit completed form"
    }}
  ],
  "reasoning": "Summary of actions planned"
}}
"""

        print(f"Calling {MODEL_NAME} with strict semantic matching rules...")
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[image_part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )

        response_text = response.text.strip()
        print(f"Gemini Raw Output: {response_text}")

        raw_decision = json.loads(response_text)

        # Normalize output into { "actions": [...] }
        if isinstance(raw_decision, list):
            actions_list = raw_decision
        elif isinstance(raw_decision, dict):
            if "actions" in raw_decision and isinstance(raw_decision["actions"], list):
                actions_list = raw_decision["actions"]
            else:
                actions_list = [raw_decision]
        else:
            actions_list = []

        normalized_actions = []
        for item in actions_list:
            if not isinstance(item, dict):
                continue
            act = item.get("action", "fill").lower()
            sel = item.get("selector") or item.get("element_id") or item.get("element") or item.get("id")
            dtype = item.get("data_type") or item.get("value") or item.get("field")
            
            # Normalize CSS selector syntax
            if sel and not sel.startswith("#") and not sel.startswith(".") and not sel.startswith("[") and not any(sel.startswith(t) for t in ["input", "button", "select", "textarea", "form", "div", "a"]):
                sel = f"#{sel}"

            normalized_actions.append({
                "action": act,
                "selector": sel,
                "data_type": dtype,
                "reasoning": item.get("reasoning", "")
            })

        print(f"Normalized {len(normalized_actions)} action(s): {normalized_actions}")
        return {"actions": normalized_actions}

    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return {
            "actions": [
                {
                    "action": "click",
                    "selector": "button[type='submit'], input[type='submit'], button",
                    "data_type": None,
                    "reasoning": f"Fallback click due to error: {str(e)}"
                }
            ]
        }

@app.post("/summarize")
async def summarize_page(data: SummarizeRequest, _auth: None = Security(verify_api_key)):
    """
    Receives the anonymized screenshot, sanitized DOM, and optional user query.
    Uses Gemini to provide an executive summary or answer specific questions about the page.
    """
    print("\n==================== [SUMMARIZE REQUEST RECEIVED] ====================")
    print(f"Target URL: {data.url}")
    print(f"DOM Snippet Length: {len(data.dom)} chars")
    print(f"User Query: {data.query}")

    try:
        # Extract base64 image data
        if "," in data.image:
            header, base64_str = data.image.split(",", 1)
            mime_type = "image/png"
            if "image/jpeg" in header:
                mime_type = "image/jpeg"
            elif "image/webp" in header:
                mime_type = "image/webp"
        else:
            base64_str = data.image
            mime_type = "image/png"

        image_bytes = base64.b64decode(base64_str)
        saved_file_path = save_client_image(image_bytes, mime_type, prefix="summarize")
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)

        user_query_clean = (data.query or "").strip()

        if user_query_clean:
            task_instruction = f"""
The user has a specific query about this webpage:
"{user_query_clean}"

Answer the user's query thoroughly, clearly, and accurately based on the webpage's visual layout (from the screenshot) and structure (from the DOM). If the page does not contain the answer, state that politely and provide the closest relevant information found on the page.
"""
        else:
            task_instruction = """
Provide a structured, insightful executive summary of this webpage. Include:
1. **Overview / Purpose**: What is this page, and what is its primary objective?
2. **Key Sections & Elements**: Main content areas, forms, interactive controls, or offerings.
3. **Important Details & Action Items**: Key takeaways, requirements, contact/support info, or next steps.
Format your response with clean Markdown (bold headings, bullet points) for readability.
"""

        prompt = f"""
You are an intelligent, privacy-preserving browsing assistant.
You are inspecting a webpage screenshot that has been sanitized locally by the browser (sensitive personal details/faces masked with black boxes) alongside its sanitized DOM structure.

=== SANITIZED DOM ===
{data.dom}
=== END DOM ===

Current page URL: {data.url}

{task_instruction}

GUIDELINES:
- Respect privacy: Any redacted tokens (like [REDACTED], [REDACTED_EMAIL], [REDACTED_NAME], or black boxes) should be treated as intentionally masked sensitive info. Do NOT try to invent or hallucinate sensitive data.
- Keep the tone helpful, professional, and clear.
"""

        print(f"Calling {MODEL_NAME} for summarization/query...")
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[image_part, prompt],
            config=types.GenerateContentConfig(
                temperature=0.2,
            ),
        )

        response_text = response.text.strip() if response.text else "No summary could be generated."
        print(f"Gemini Summary Output ({len(response_text)} chars)")

        return {
            "summary": response_text,
            "query": user_query_clean if user_query_clean else None,
            "url": data.url,
            "status": "success"
        }

    except Exception as e:
        print(f"Error in /summarize: {e}")
        return {
            "summary": f"Unable to summarize page due to error: {str(e)}",
            "query": data.query,
            "url": data.url,
            "status": "error"
        }

if __name__ == "__main__":
    import uvicorn
    import socket
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        in_use = s.connect_ex(('127.0.0.1', port)) == 0
    if in_use and port == 8000 and not os.environ.get("PORT"):
        print(f"[PORT CONFLICT] Port {port} is currently in use. Falling back to port 8001.")
        port = 8001

    print(f"Starting Privacy Vision Agent on http://{host}:{port} with {MODEL_NAME}...")
    uvicorn.run(app, host=host, port=port)

