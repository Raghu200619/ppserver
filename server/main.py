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

# ==============================================================================
# LOCAL RUNNING MODELS CONFIGURATION & HELPERS (COMMENTED)
# ==============================================================================
# To use local models (Ollama, LM Studio, vLLM, llama-server, LocalAI, etc.)
# instead of or as fallback to Gemini, uncomment and configure this section:
#
# import requests
#
# USE_LOCAL_MODEL = os.environ.get("USE_LOCAL_MODEL", "false").lower() == "true"
# LOCAL_PROVIDER = os.environ.get("LOCAL_PROVIDER", "ollama")  # "ollama" or "openai_compatible"
#
# # 1. Ollama Configuration (Default endpoint: http://localhost:11434)
# # Supports vision models: llama3.2-vision, qwen2.5-vl, llava, minicpm-v, bakllava
# LOCAL_OLLAMA_URL = os.environ.get("LOCAL_OLLAMA_URL", "http://localhost:11434/api/generate")
# LOCAL_OLLAMA_MODEL = os.environ.get("LOCAL_OLLAMA_MODEL", "llama3.2-vision")
#
# # 2. OpenAI-Compatible Local Server (LM Studio: http://localhost:1234, vLLM: http://localhost:8000, llama.cpp: http://localhost:8080)
# LOCAL_OPENAI_COMPATIBLE_URL = os.environ.get("LOCAL_OPENAI_COMPATIBLE_URL", "http://localhost:1234/v1/chat/completions")
# LOCAL_OPENAI_MODEL = os.environ.get("LOCAL_OPENAI_MODEL", "local-vision-model")
#
# def call_local_ollama_vision(prompt: str, base64_image: str, model: str = LOCAL_OLLAMA_MODEL, json_format: bool = False) -> str:
#     """
#     Sends a multimodal prompt + screenshot to a locally running Ollama instance.
#     """
#     payload = {
#         "model": model,
#         "prompt": prompt,
#         "images": [base64_image],
#         "stream": False,
#         "options": {
#             "temperature": 0.1
#         }
#     }
#     if json_format:
#         payload["format"] = "json"
#     
#     res = requests.post(LOCAL_OLLAMA_URL, json=payload, timeout=180)
#     res.raise_for_status()
#     data = res.json()
#     return data.get("response", "").strip()
#
# def call_local_openai_compatible_vision(prompt: str, base64_image: str, mime_type: str = "image/png", model: str = LOCAL_OPENAI_MODEL, json_format: bool = False) -> str:
#     """
#     Sends a multimodal prompt + screenshot to any local OpenAI-compatible server (LM Studio, vLLM, llama-server).
#     """
#     payload = {
#         "model": model,
#         "messages": [
#             {
#                 "role": "user",
#                 "content": [
#                     {"type": "text", "text": prompt},
#                     {
#                         "type": "image_url",
#                         "image_url": {
#                             "url": f"data:{mime_type};base64,{base64_image}"
#                         }
#                     }
#                 ]
#             }
#         ],
#         "temperature": 0.1
#     }
#     if json_format:
#         payload["response_format"] = {"type": "json_object"}
#     
#     res = requests.post(LOCAL_OPENAI_COMPATIBLE_URL, json=payload, timeout=180)
#     res.raise_for_status()
#     data = res.json()
#     return data["choices"][0]["message"]["content"].strip()
#
# # 3. Optional: In-process Hugging Face Transformers pipeline (e.g. Qwen2-VL or LLaVA)
# # def call_local_transformers_vision(prompt: str, image_bytes: bytes) -> str:
# #     from PIL import Image
# #     import io
# #     import torch
# #     from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
# #
# #     model = Qwen2VLForConditionalGeneration.from_pretrained("Qwen/Qwen2-VL-7B-Instruct", torch_dtype="auto", device_map="auto")
# #     processor = AutoProcessor.from_pretrained("Qwen/Qwen2-VL-7B-Instruct")
# #     image = Image.open(io.BytesIO(image_bytes))
# #     messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
# #     text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
# #     inputs = processor(text=[text], images=[image], padding=True, return_tensors="pt").to("cuda")
# #     generated_ids = model.generate(**inputs, max_new_tokens=512)
# #     return processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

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

        # ==============================================================================
        # [LOCAL MODEL INFERENCE FOR /analyze] (COMMENTED)
        # To execute using a local model instead of Gemini, uncomment ONE of the options:
        #
        # # Option 1: Local Ollama (llama3.2-vision, qwen2.5-vl, llava)
        # print(f"Calling Local Ollama Model ({LOCAL_OLLAMA_MODEL})...")
        # response_text = call_local_ollama_vision(prompt=prompt, base64_image=base64_str, json_format=True)
        #
        # # Option 2: Local OpenAI-compatible server (LM Studio / vLLM / llama-server)
        # # print(f"Calling Local OpenAI-compatible Model ({LOCAL_OPENAI_MODEL})...")
        # # response_text = call_local_openai_compatible_vision(prompt=prompt, base64_image=base64_str, mime_type=mime_type, json_format=True)
        # ==============================================================================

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
        print(f"Raw Output: {response_text}")

        # Clean markdown code fences if output is wrapped in ```json ... ``` (common in local models)
        cleaned_json = response_text
        if cleaned_json.startswith("```"):
            cleaned_json = cleaned_json.split("\n", 1)[-1]
            if cleaned_json.endswith("```"):
                cleaned_json = cleaned_json.rsplit("```", 1)[0]
            cleaned_json = cleaned_json.strip()

        raw_decision = json.loads(cleaned_json)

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

        # ==============================================================================
        # [LOCAL MODEL INFERENCE FOR /summarize] (COMMENTED)
        # To execute using a local model instead of Gemini, uncomment ONE of the options:
        #
        # # Option 1: Local Ollama (llama3.2-vision, qwen2.5-vl, llava)
        # print(f"Calling Local Ollama Model ({LOCAL_OLLAMA_MODEL}) for summary...")
        # response_text = call_local_ollama_vision(prompt=prompt, base64_image=base64_str, json_format=False)
        #
        # # Option 2: Local OpenAI-compatible server (LM Studio / vLLM / llama-server)
        # # print(f"Calling Local OpenAI-compatible Model ({LOCAL_OPENAI_MODEL}) for summary...")
        # # response_text = call_local_openai_compatible_vision(prompt=prompt, base64_image=base64_str, mime_type=mime_type, json_format=False)
        # ==============================================================================

        print(f"Calling {MODEL_NAME} for summarization/query...")
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[image_part, prompt],
            config=types.GenerateContentConfig(
                temperature=0.2,
            ),
        )

        response_text = response.text.strip() if response.text else "No summary could be generated."
        print(f"Summary Output ({len(response_text)} chars)")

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

