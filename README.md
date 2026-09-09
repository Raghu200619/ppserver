# 🛡️ Privacy Vision Agent (PPServer)

A privacy-preserving, AI-powered browser automation and webpage intelligence system. The system runs real-time client-side sanitization inside a Chrome Extension to mask faces, PII (Personally Identifiable Information), and sensitive form fields locally before sending sanitized context to a Google Gemini-backed FastAPI server for reasoning and automation.

---

## 📑 Table of Contents
- [Architecture & How It Works](#-architecture--how-it-works)
- [Key Features](#-key-features)
- [System Requirements](#-system-requirements)
- [Project Directory Structure](#-project-directory-structure)
- [Setup & Installation](#-setup--installation)
  - [1. Backend Server Setup (Local)](#1-backend-server-setup-local)
  - [2. Backend Server Setup (Docker)](#2-backend-server-setup-docker)
  - [3. Backend Server Deployment (Render Cloud - Free)](#3-backend-server-deployment-render-cloud---free)
  - [4. Chrome Extension Setup](#4-chrome-extension-setup)
- [Extension Configuration & Usage](#-extension-configuration--usage)
  - [Connecting to Backend](#connecting-to-backend)
  - [Managing the Local Secure Vault](#managing-the-local-secure-vault)
  - [Form Autofill & Vision Automation](#form-autofill--vision-automation)
  - [Ask & Summarize Webpage](#ask--summarize-webpage)
- [Security & Privacy Model](#-security--privacy-model)
- [Troubleshooting](#-troubleshooting)

---

## 🏗️ Architecture & How It Works

```mermaid
flowchart TD
    subgraph Browser ["🌐 Browser / Client (Zero-Trust Privacy Engine)"]
        Tab["Webpage Tab (DOM + Visuals)"] --> CS["Content Script (Sanitization)"]
        CS -->|"Face Detection (Chromium/WASM)"| Mask["Black-Box Masking Canvas"]
        CS -->|"DOM Tree Pruning"| CleanDOM["Sanitized DOM Snippet"]
        Vault[("Local Encrypted Vault (Names, Emails, Phones, Custom)")]
    end

    subgraph Server ["⚡ Backend Server (FastAPI + Gemini)"]
        CleanDOM & Mask -->|"POST /analyze or /summarize (HTTPS)"| API["FastAPI Server"]
        API -->|"Gemini 3.5 Flash-Lite Prompt"| Gemini["Google Gemini API"]
        Gemini -->|"Semantic Mapping & Plan"| API
    end

    API -->|"Action Keys (e.g. user_name -> #fullname)"| ExtensionUI["Extension Popup"]
    ExtensionUI -->|"Re-hydrate Vault Values Locally"| Autofill["Fill Input Fields on Active Tab"]
```

1. **Client-Side Visual Redaction**: When an action is triggered, the extension captures the tab screenshot and redacts faces, avatars, and sensitive inputs right on an HTML5 canvas before any bytes leave your machine.
2. **DOM Sanitization**: Removes inline script data, cookies, local storage tokens, and masks values inside form fields with placeholders (`[REDACTED]`).
3. **Cloud Vision Reasoning**: The sanitized image and clean DOM structure are forwarded to the FastAPI backend, which invokes **Gemini 3.5 Flash-Lite**. Gemini plans the form fills or produces structured summaries.
4. **Local Re-hydration**: Gemini only returns abstract semantic keys (e.g. `fill 'user_email' into selector '#email'`). Your private data is merged **strictly inside your local browser** from the Vault, ensuring your sensitive credentials are never transmitted to Gemini or stored in server logs.

---

## ✨ Key Features

- **Vision Shield**: Automatic detection and pixel-level redaction of faces and person profiles.
- **Local Vault Storage**: Sensitive credentials (name, email, phone, DOB, addresses, custom fields) stored exclusively in `chrome.storage.local`.
- **Zero Raw Data Exposure**: Gemini reasons only about sanitized layouts and semantic keys; actual values are filled in client-side.
- **Executive Summaries & Q&A**: Ask questions or summarize any complex article or dashboard with visual awareness.
- **Dual Server Modes**: Run locally (`http://127.0.0.1:8000`) or deploy as a container on Render free tier (`https://<service>.onrender.com`).
- **Optional Server API Key**: Protect public cloud deployments against unauthorized quota drainage with `X-API-Key`.

---

## 💻 System Requirements

- **Operating System**: Windows, macOS, or Linux
- **Browser**: Google Chrome, Brave, Microsoft Edge, or any Chromium-based browser (version 109+)
- **Python**: Python 3.10 or higher
- **Google Gemini API Key**: Free API key from [Google AI Studio](https://aistudio.google.com/)
- *(Optional)* **Docker Desktop**: If running the backend as a container locally

---

## 📁 Project Directory Structure

```text
├── extension/                       # Chrome Extension (Manifest V3)
│   ├── manifest.json               # Extension metadata and permissions
│   ├── popup.html                  # Popup interface (Vault, Chat, Settings)
│   ├── popup.js                    # Popup logic & API communication
│   ├── content.js                  # In-page DOM & visual sanitization engine
│   ├── background.js               # Extension service worker
│   ├── transformers.min.js         # In-browser HuggingFace transformers library
│   ├── ort-wasm.wasm               # ONNX Runtime WebAssembly binaries
│   └── models/                     # In-browser models and tokenizers
│
├── server/                          # FastAPI Backend
│   ├── main.py                     # FastAPI application endpoints
│   ├── requirements.txt            # Python dependencies
│   ├── Dockerfile                  # Container definition for Docker & Render
│   ├── .dockerignore               # Container build exclusions
│   ├── .env                        # Local environment variables (Gemini key)
│   └── received_images/            # Saved sanitized screenshots (container/local)
│
├── render.yaml                      # Blueprint configuration for 1-click Render deploy
└── README.md                        # Project documentation
```

---

## 🚀 Setup & Installation

### 1. Backend Server Setup (Local)

#### Step 1.1: Open Terminal & Navigate to Server Directory
```powershell
cd c:\Users\RAGHAVENDRA\OneDrive\Desktop\sih26171\server
```

#### Step 1.2: Create and Activate a Python Virtual Environment
```powershell
# Create venv
python -m venv venv

# Activate on Windows PowerShell:
.\venv\Scripts\Activate.ps1
```

#### Step 1.3: Install Dependencies
```powershell
pip install -r requirements.txt
```

#### Step 1.4: Configure `.env` File
Create or edit `server/.env`:
```env
# Required: Google Gemini API Key from https://aistudio.google.com/
GEMINI_API_KEY=your_gemini_api_key_here

# Optional: Server security key (leave blank for local development)
SERVER_API_KEY=
```

#### Step 1.5: Start the Server
```powershell
python main.py
```
You should see:
```text
Starting Privacy Vision Agent on http://0.0.0.0:8000 with gemini-3.5-flash-lite...
INFO: Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```
Verify the server by visiting `http://127.0.0.1:8000/` in your browser. You should receive:
```json
{"status": "online", "model": "gemini-3.5-flash-lite"}
```

---

### 2. Backend Server Setup (Docker)

If you prefer running the server in a local Docker container:

```powershell
# In project root:
docker build -t privacy-vision-server -f server/Dockerfile server

# Run container (injecting your Gemini key):
docker run -p 8000:8000 -e GEMINI_API_KEY="your_gemini_api_key_here" privacy-vision-server
```

---

### 3. Backend Server Deployment (Render Cloud - Free)

Deploy your server to Render so your extension can connect from anywhere without keeping your computer running.

1. **Push to GitHub**:
   Push this project to your GitHub account:
   ```powershell
   git init
   git add .
   git commit -m "Deploy privacy vision agent"
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   git push -u origin main
   ```
2. **Create Render Service**:
   - Go to [dashboard.render.com](https://dashboard.render.com) $\rightarrow$ **New +** $\rightarrow$ **Web Service**.
   - Connect your GitHub repository.
   - Configure:
     - **Name**: `privacy-vision-agent`
     - **Root Directory**: `server`
     - **Runtime**: `Docker`
     - **Instance Type**: `Free` ($0/mo)
3. **Environment Variables**:
   Add in the Render dashboard:
   - `GEMINI_API_KEY`: *(Your Google AI Studio Gemini key)*
   - `SERVER_API_KEY`: *(Optional secret, e.g. `my-super-secret-key`)*
4. **Deploy**:
   Click **Deploy Web Service**. Render provides a secure HTTPS URL:
   `https://privacy-vision-agent.onrender.com`

---

### 4. Chrome Extension Setup

#### Step 4.1: Open Chrome Extensions Page
In your Chromium browser address bar, navigate to:
```text
chrome://extensions/
```

#### Step 4.2: Enable Developer Mode
Toggle the **Developer mode** switch in the top-right corner to **ON**.

#### Step 4.3: Load the Unpacked Extension
1. Click the **Load unpacked** button in the top-left.
2. Select the `extension` folder from this project:
   ```text
   c:\Users\RAGHAVENDRA\OneDrive\Desktop\sih26171\extension
   ```
3. The **Privacy Vision Agent** extension icon will appear in your Chrome toolbar.
4. Pin the extension to your toolbar for easy access.

---

## ⚙️ Extension Configuration & Usage

### Connecting to Backend

1. Click the extension icon to open the popup.
2. Click the **⚙️ Settings** tab at the bottom.
3. In the **Backend Server API** input field:
   - For local server: `http://127.0.0.1:8000`
   - For Render cloud server: `https://<your-service-name>.onrender.com`
4. If you set a `SERVER_API_KEY` on Render, enter it into **Server API Key (Optional)**.
5. Click **Test Ping**:
   - Status will show: 🟢 **Connected / Reachable**.

> [!TIP]
> **Render Free Tier Cold Starts**:
> Render's free tier sleeps after 15 minutes of inactivity. The first ping can take ~30–40 seconds to wake the service. Subsequent requests respond immediately.

---

### Managing the Local Secure Vault

Your private information remains 100% on your device:

1. In the extension popup, navigate to the **Vault** tab.
2. Fill in your personal details (Full Name, Email, Phone, Address, DOB, Title).
3. Click **+ Add Custom Field** to store custom keys (e.g., `github_url`, `portfolio`, `linkedin_profile`).
4. Click **Save Vault**. All items are stored in encrypted browser local storage.

---

### Form Autofill & Vision Automation

1. Navigate to any website with a form (e.g., job application, registration page, survey).
2. Click the **Privacy Vision Agent** extension.
3. Click **⚡ Auto-Fill Page Form** or provide instructions (e.g., *"Fill applicant details and check agree to terms"*).
4. **The Agent will:**
   - Detect faces/profiles on screen and mask them with black boxes.
   - Sanitize the DOM tree.
   - Send the sanitized payload to Gemini.
   - Receive the matching plan and autofill your vault values directly into the active tab.

---

### Ask & Summarize Webpage

1. On any webpage (news article, report, documentation, dashboard):
2. Click the **Assistant** tab.
3. Either click **📄 Summarize Page** for an executive brief, or type a query into the prompt input (e.g., *"What are the payment terms mentioned on this page?"*).
4. The agent analyzes the page context and returns an answer instantly.

---

## 🔒 Security & Privacy Model

| Component | Storage Location | Sensitivity | What Leaves Your Device |
| :--- | :--- | :--- | :--- |
| **Vault Data (PII)** | `chrome.storage.local` | High (Private) | **NEVER** leaves your browser. |
| **Page Screenshots** | HTML5 Canvas | Medium | Masked locally; faces and PII black-boxed before upload. |
| **Page DOM** | Memory | Medium | Sanitized DOM snippet with script tags and values stripped. |
| **Gemini Output** | In-flight JSON | Low | Semantic mapping directives (e.g., `fill: user_email`). |

---

## 🛠️ Troubleshooting

### 1. Extension Shows "Offline (Server unreachable)"
- **Local Server**: Ensure `python main.py` is running in your terminal and listening on port 8000.
- **Render Server**: Free instances sleep after 15 minutes. Wait 30 seconds and click **Test Ping** again.
- **HTTPS vs HTTP**: If connecting to a remote server, Chrome requires `https://`. Only `http://127.0.0.1` is permitted over plain HTTP.

### 2. "Unauthorized: Invalid or missing X-API-Key header"
- If you set a `SERVER_API_KEY` in the server `.env` or Render dashboard, make sure the identical string is entered in the extension's **⚙️ Settings** $\rightarrow$ **Server API Key** field.

### 3. Extension Fails to Load in Chrome
- Ensure you selected the `extension` subfolder containing `manifest.json`, not the project root.
- Ensure **Developer mode** is enabled at `chrome://extensions/`.

---

## 📜 License & Acknowledgements
Built for privacy-first intelligent web automation using Chromium APIs, ONNX Runtime Web, FastAPI, and Google Gemini.
