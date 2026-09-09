import os
import subprocess
import fitz

def generate_user_manual():
    workspace = os.path.dirname(os.path.abspath(__file__))
    output_html = os.path.join(workspace, "Privacy_Vision_Agent_User_Manual_temp.html")
    output_pdf = os.path.join(workspace, "Privacy_Vision_Agent_User_Manual.pdf")
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome_path):
        chrome_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

    html_content = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Privacy Vision Agent - Comprehensive User Manual & Operations Guide</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        @page {
            size: A4;
            margin: 11mm 12mm 11mm 12mm;
            @bottom-right {
                content: "Page " counter(page);
                font-family: 'Inter', sans-serif;
                font-size: 7.5pt;
                color: #64748b;
            }
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            color: #1e293b;
            background-color: #ffffff;
            line-height: 1.38;
            font-size: 8.6pt;
        }

        .section-page {
            page-break-before: always;
            position: relative;
            min-height: 270mm;
            max-height: 275mm;
            overflow: hidden;
        }

        .section-page:first-of-type {
            page-break-before: avoid;
        }

        /* Top Header */
        .manual-header {
            border-bottom: 2.5px solid #2563eb;
            padding-bottom: 8px;
            margin-bottom: 10px;
        }

        .badge-row {
            display: flex;
            gap: 6px;
            margin-bottom: 5px;
            flex-wrap: wrap;
        }

        .badge {
            display: inline-block;
            background: #eff6ff;
            color: #1d4ed8;
            border: 1px solid #bfdbfe;
            padding: 2px 7px;
            border-radius: 9999px;
            font-size: 6.8pt;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .badge-success { background: #ecfdf5; color: #047857; border-color: #a7f3d0; }
        .badge-warning { background: #fffbeb; color: #b45309; border-color: #fde68a; }
        .badge-danger { background: #fef2f2; color: #b91c1c; border-color: #fecaca; }
        .badge-purple { background: #faf5ff; color: #7e22ce; border-color: #e9d5ff; }
        .badge-dark { background: #0f172a; color: #f8fafc; border-color: #334155; }

        .manual-title {
            font-size: 17pt;
            font-weight: 800;
            color: #0f172a;
            letter-spacing: -0.02em;
            line-height: 1.15;
            margin-bottom: 2px;
        }

        .manual-subtitle {
            font-size: 8.4pt;
            color: #475569;
            font-weight: 500;
        }

        .section-title {
            font-size: 11.5pt;
            font-weight: 700;
            color: #0f172a;
            border-left: 4px solid #2563eb;
            padding-left: 8px;
            margin: 10px 0 7px 0;
            letter-spacing: -0.01em;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .section-title .sec-tag {
            font-size: 7.2pt;
            font-weight: 600;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .subsection-title {
            font-size: 9.3pt;
            font-weight: 700;
            color: #1e293b;
            margin: 7px 0 4px 0;
        }

        p {
            margin-bottom: 6px;
            color: #334155;
            text-align: justify;
        }

        /* Callouts */
        .callout {
            border-radius: 6px;
            padding: 7px 10px;
            margin: 7px 0;
            font-size: 8pt;
            line-height: 1.35;
            border-left: 3.5px solid #cbd5e1;
            background: #f8fafc;
        }

        .callout-info { border-left-color: #3b82f6; background: #eff6ff; color: #1e40af; }
        .callout-success { border-left-color: #10b981; background: #ecfdf5; color: #065f46; }
        .callout-warning { border-left-color: #f59e0b; background: #fffbeb; color: #92400e; }
        .callout-danger { border-left-color: #ef4444; background: #fef2f2; color: #991b1b; }
        .callout-title { font-weight: 700; margin-bottom: 2px; text-transform: uppercase; font-size: 7.2pt; letter-spacing: 0.04em; }

        /* Grids & Cards */
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 7px 0; }
        .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 7px; margin: 7px 0; }
        .grid-4 { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 6px; margin: 7px 0; }

        .card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 8px;
        }

        .card-header {
            font-size: 8.5pt;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 4px;
            display: flex;
            align-items: center;
            gap: 5px;
        }

        /* Step Cards */
        .step-container {
            display: flex;
            flex-direction: column;
            gap: 6px;
            margin: 6px 0;
        }

        .step-card {
            display: flex;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            overflow: hidden;
        }

        .step-badge {
            background: #2563eb;
            color: #ffffff;
            font-weight: 800;
            font-size: 9.5pt;
            width: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }

        .step-badge.emerald { background: #059669; }
        .step-badge.amber { background: #d97706; }
        .step-badge.purple { background: #7c3aed; }
        .step-badge.dark { background: #0f172a; }

        .step-content {
            padding: 6px 9px;
            flex-grow: 1;
        }

        .step-title {
            font-size: 8.6pt;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 2px;
        }

        .step-desc {
            font-size: 7.8pt;
            color: #475569;
            line-height: 1.3;
        }

        /* Tables */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 6px 0;
            font-size: 7.7pt;
        }

        th {
            background: #f1f5f9;
            color: #334155;
            text-align: left;
            padding: 4px 6px;
            font-weight: 700;
            border: 1px solid #cbd5e1;
            font-size: 7.3pt;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }

        td {
            padding: 4px 6px;
            border: 1px solid #e2e8f0;
            color: #334155;
            vertical-align: top;
        }

        tr:nth-child(even) td {
            background: #f8fafc;
        }

        /* Code & Keyboard */
        code {
            font-family: 'JetBrains Mono', monospace;
            background: #f1f5f9;
            color: #0f172a;
            padding: 1px 4px;
            border-radius: 4px;
            font-size: 7.5pt;
            border: 1px solid #e2e8f0;
        }

        pre {
            background: #0f172a;
            color: #f8fafc;
            padding: 7px 9px;
            border-radius: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 7.3pt;
            line-height: 1.35;
            margin: 5px 0;
            overflow: hidden;
        }

        kbd {
            font-family: 'JetBrains Mono', monospace;
            background: #f8fafc;
            color: #1e293b;
            border: 1px solid #94a3b8;
            border-bottom: 2px solid #64748b;
            border-radius: 4px;
            padding: 1px 5px;
            font-size: 7.2pt;
            font-weight: 600;
            display: inline-block;
        }

        /* Flow Diagrams */
        .flow-pipeline {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            padding: 8px 10px;
            margin: 7px 0;
        }

        .flow-node {
            background: #ffffff;
            border: 1.5px solid #2563eb;
            border-radius: 6px;
            padding: 5px 7px;
            text-align: center;
            flex: 1;
            box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        }

        .flow-node.emerald { border-color: #059669; }
        .flow-node.purple { border-color: #7c3aed; }
        .flow-node.amber { border-color: #d97706; }
        .flow-node.dark { border-color: #0f172a; }

        .flow-node-title {
            font-size: 7.5pt;
            font-weight: 700;
            color: #0f172a;
        }

        .flow-node-desc {
            font-size: 6.5pt;
            color: #64748b;
            margin-top: 1px;
        }

        .flow-arrow {
            font-size: 10pt;
            color: #94a3b8;
            font-weight: 800;
            padding: 0 4px;
            flex-shrink: 0;
        }

        /* UI Mock Box */
        .ui-mock {
            border: 1.5px solid #334155;
            border-radius: 6px;
            background: #0f172a;
            color: #f8fafc;
            padding: 6px 9px;
            margin: 6px 0;
            font-size: 7.5pt;
        }

        .ui-mock-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #334155;
            padding-bottom: 4px;
            margin-bottom: 5px;
            font-weight: 700;
            color: #38bdf8;
            font-size: 7.2pt;
        }

        .footer-note {
            position: absolute;
            bottom: 2px;
            left: 0;
            right: 0;
            display: flex;
            justify-content: space-between;
            font-size: 6.8pt;
            color: #94a3b8;
            border-top: 1px solid #e2e8f0;
            padding-top: 3px;
        }
    </style>
</head>
<body>

    <!-- ========================================== PAGE 1 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge badge-dark">DOCUMENT ID: PVA-V5-USERMANUAL</span>
                <span class="badge badge-success">VERSION 5.0 RELEASE</span>
                <span class="badge">CHROME EXTENSION MV3</span>
                <span class="badge badge-purple">FASTAPI + GEMINI 2.5</span>
                <span class="badge badge-warning">OPERATIONAL GUIDE</span>
            </div>
            <h1 class="manual-title">Privacy Vision Agent: Complete User Manual</h1>
            <div class="manual-subtitle">Standard Operating Procedures, In-Browser AI Guardrails, Autonomous Form Filling & Encrypted Vault Management</div>
        </div>

        <div class="callout callout-info" style="margin-top: 4px;">
            <div class="callout-title">EXECUTIVE PURPOSE & CORE VALUE PROPOSITION</div>
            Privacy Vision Agent is a next-generation Chrome Extension (Manifest V3) and local FastAPI backend engine designed to give knowledge workers, researchers, and enterprises the full reasoning power of multimodal LLMs (Google Gemini 2.5 Flash Lite) <strong>without exposing Personally Identifiable Information (PII), confidential credentials, or proprietary corporate data</strong>. All sanitization, surrogate tokenization, and encryption occur on the client machine prior to any network dispatch.
        </div>

        <div class="section-title">
            <span>1. System Architecture & Zero-Knowledge Workflow</span>
            <span class="sec-tag">ARCHITECTURAL BOUNDARIES</span>
        </div>

        <p>
            The agent enforces a strict <strong>Three-Tier Privacy Boundary</strong>. The browser never submits raw DOM trees, passwords, credit cards, or user identity profiles across the wire. Instead, all text is passed through local on-device sanitizers, sensitive tokens are replaced with synthetic surrogates, and real values are only reconstituted directly within the local DOM execution context.
        </p>

        <div class="flow-pipeline">
            <div class="flow-node">
                <div class="flow-node-title">Active Web Page</div>
                <div class="flow-node-desc">Target Form / Document</div>
            </div>
            <div class="flow-arrow">&rarr;</div>
            <div class="flow-node purple">
                <div class="flow-node-title">Local DOM TreeWalker</div>
                <div class="flow-node-desc">Filters Scripts & Styles</div>
            </div>
            <div class="flow-arrow">&rarr;</div>
            <div class="flow-node emerald">
                <div class="flow-node-title">On-Device Sanitizer</div>
                <div class="flow-node-desc">Surrogate Redaction Matrix</div>
            </div>
            <div class="flow-arrow">&rarr;</div>
            <div class="flow-node dark">
                <div class="flow-node-title">Gemini 2.5 Cloud</div>
                <div class="flow-node-desc">Sees 100% Scrubbed Data</div>
            </div>
            <div class="flow-arrow">&rarr;</div>
            <div class="flow-node amber">
                <div class="flow-node-title">Local Vault Fill</div>
                <div class="flow-node-desc">Client-Side Autofill</div>
            </div>
        </div>

        <div class="section-title">
            <span>2. Core Capabilities Matrix</span>
            <span class="sec-tag">FEATURE BREAKDOWN</span>
        </div>

        <table>
            <thead>
                <tr>
                    <th style="width: 22%;">Feature Module</th>
                    <th style="width: 28%;">Privacy Mechanism</th>
                    <th style="width: 30%;">Operational Benefit</th>
                    <th style="width: 20%;">Execution Location</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>Autonomous Form Filler</strong></td>
                    <td>Pre-Flight Redaction Inspector & Surrogate Mapping</td>
                    <td>Fills complex KYC, job applications, and enterprise forms in 1-click without sharing credentials.</td>
                    <td><span class="badge">Popup + Content Script</span></td>
                </tr>
                <tr>
                    <td><strong>Context-Aware Summarizer</strong></td>
                    <td>Dual Regex + On-Device BERT NER Token Scrubbing</td>
                    <td>Summarizes medical records, legal contracts, and portals; verifies 0 PII sent to cloud.</td>
                    <td><span class="badge badge-purple">Extension + FastAPI</span></td>
                </tr>
                <tr>
                    <td><strong>Chrome Gemini Guard</strong></td>
                    <td>In-Flight Prompt Sanitization via <kbd>Alt+G</kbd></td>
                    <td>Instant floating AI assistant on any page without switching tabs or exposing secret queries.</td>
                    <td><span class="badge badge-success">In-Page Overlay</span></td>
                </tr>
                <tr>
                    <td><strong>Encrypted Identity Vault</strong></td>
                    <td>PBKDF2 (100k rounds) + AES-256-GCM Encryption</td>
                    <td>Safely stores full identities, contact details, and tax IDs in local Chrome storage.</td>
                    <td><span class="badge badge-dark">100% Client-Side</span></td>
                </tr>
                <tr>
                    <td><strong>Screenshot Vision Shield</strong></td>
                    <td>Universal Chromaticity + Native FaceDetector</td>
                    <td>Auto-pixelates avatars, human faces, and document regions on canvas before saving.</td>
                    <td><span class="badge badge-warning">Local Canvas API</span></td>
                </tr>
            </tbody>
        </table>

        <div class="section-title">
            <span>3. How to Use This Manual</span>
            <span class="sec-tag">OPERATOR GUIDE ROLES</span>
        </div>

        <div class="grid-3">
            <div class="card">
                <div class="card-header">🧑‍💻 General Operator</div>
                <p style="font-size: 7.5pt; margin-bottom: 0;">Follow <strong>Pages 2–5</strong> for installation, unlocking the vault, filling job applications, and summarizing confidential documents.</p>
            </div>
            <div class="card">
                <div class="card-header">🛡️ Enterprise Privacy Officer</div>
                <p style="font-size: 7.5pt; margin-bottom: 0;">Inspect <strong>Pages 4, 6 & 7</strong> to review Pre-Flight Redaction audits, cryptographic isolation, and zero-knowledge cloud dispatches.</p>
            </div>
            <div class="card">
                <div class="card-header">⚙️ System Administrator</div>
                <p style="font-size: 7.5pt; margin-bottom: 0;">Refer to <strong>Pages 2 & 8</strong> for Python environment management, custom port binding, firewall configurations, and troubleshooting.</p>
            </div>
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 1: Architecture & Overview &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 2 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 2</span>
                <span class="badge badge-success">SETUP & DEPLOYMENT</span>
                <span class="badge badge-purple">FASTAPI BACKEND</span>
                <span class="badge">CHROME LOAD UNPACKED</span>
            </div>
            <h1 class="manual-title">Installation & Quick-Start Setup Guide</h1>
            <div class="manual-subtitle">Complete instructions for launching the Python backend and loading the Chrome extension</div>
        </div>

        <div class="section-title">
            <span>1. System Requirements & Prerequisites</span>
            <span class="sec-tag">MINIMUM SPECIFICATIONS</span>
        </div>

        <div class="grid-4">
            <div class="card">
                <div class="card-header">💻 Operating System</div>
                <div style="font-size: 7.5pt; color: #475569;">Windows 10/11 (64-bit), macOS 12+ (Apple Silicon or Intel), or Linux (Ubuntu 20.04+).</div>
            </div>
            <div class="card">
                <div class="card-header">🌐 Web Browser</div>
                <div style="font-size: 7.5pt; color: #475569;">Google Chrome 120+, Microsoft Edge 120+, Brave, or any Chromium-based browser with MV3 support.</div>
            </div>
            <div class="card">
                <div class="card-header">🐍 Python Runtime</div>
                <div style="font-size: 7.5pt; color: #475569;">Python 3.10, 3.11, or 3.12 with <code>pip</code> package manager and standard networking access.</div>
            </div>
            <div class="card">
                <div class="card-header">🔑 Gemini API Key</div>
                <div style="font-size: 7.5pt; color: #475569;">Free or paid Google AI Studio API key for multimodal reasoning (Gemini 2.5 Flash Lite).</div>
            </div>
        </div>

        <div class="section-title">
            <span>2. Step-by-Step Setup: Python Backend Server</span>
            <span class="sec-tag">BACKEND INITIALIZATION</span>
        </div>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge">01</div>
                <div class="step-content">
                    <div class="step-title">Open Terminal in Project Directory</div>
                    <div class="step-desc">Open PowerShell, Command Prompt, or Terminal and navigate to the project directory: <code>cd c:\Users\RAGHAVENDRA\OneDrive\Desktop\sih26171</code>.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">02</div>
                <div class="step-content">
                    <div class="step-title">Install Required Python Dependencies</div>
                    <div class="step-desc">Ensure all packages are installed: <code>pip install -r server/requirements.txt</code> (installs FastAPI, Uvicorn, Requests, Python-dotenv, PyMuPDF).</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">03</div>
                <div class="step-content">
                    <div class="step-title">Verify or Configure the Gemini API Key</div>
                    <div class="step-desc">Open <code>server/.env</code> and configure your API key:
                        <pre>GEMINI_API_KEY=AIzaSyYourActualGoogleGeminiApiKeyHere</pre>
                    </div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">04</div>
                <div class="step-content">
                    <div class="step-title">Launch the Backend Server</div>
                    <div class="step-desc">Run: <code>python -u server/main.py</code>. The server will detect port 8000 (or auto-fallback to 8001 if 8000 is occupied). You will see:
                        <pre>Starting Privacy Vision Agent on http://127.0.0.1:8000 with gemini-3.5-flash-lite...
INFO: Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)</pre>
                    </div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">05</div>
                <div class="step-content">
                    <div class="step-title">Verify Backend Health Status</div>
                    <div class="step-desc">Open your browser or run <code>curl http://127.0.0.1:8000/</code>. The expected response is:
                        <code>{"status": "online", "model": "gemini-3.5-flash-lite"}</code>.
                    </div>
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>3. Step-by-Step Setup: Chrome Browser Extension</span>
            <span class="sec-tag">EXTENSION DEPLOYMENT</span>
        </div>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge emerald">01</div>
                <div class="step-content">
                    <div class="step-title">Open Chrome Extensions Management Page</div>
                    <div class="step-desc">In Google Chrome, navigate to the URL: <code>chrome://extensions</code>.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">02</div>
                <div class="step-content">
                    <div class="step-title">Enable Developer Mode Toggle</div>
                    <div class="step-desc">Locate the <strong>Developer mode</strong> toggle in the top-right corner of the extensions page and switch it <strong>ON</strong>.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">03</div>
                <div class="step-content">
                    <div class="step-title">Load Unpacked Extension Folder</div>
                    <div class="step-desc">Click the <strong>Load unpacked</strong> button on the top-left toolbar. Browse to and select the <code>sih26171/extension</code> directory.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">04</div>
                <div class="step-content">
                    <div class="step-title">Pin the Extension for Quick Access</div>
                    <div class="step-desc">Click the Chrome Puzzle Piece icon (Extensions) in the top-right toolbar and click the <strong>Pin</strong> icon next to <em>Privacy Vision Agent</em>.</div>
                </div>
            </div>
        </div>

        <div class="callout callout-warning">
            <div class="callout-title">POST-UPDATE EXTENSION RELOAD TIP</div>
            Whenever you pull updates or modify files in the <code>extension/</code> folder, return to <code>chrome://extensions</code> and click the circular <strong>Reload</strong> icon on the Privacy Vision Agent card. Then refresh any open web pages to bind the updated content script.
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 2: Installation & Quick-Start &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 3 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 3</span>
                <span class="badge badge-dark">ENCRYPTED LOCAL VAULT</span>
                <span class="badge badge-success">AES-256-GCM</span>
                <span class="badge badge-purple">PBKDF2 DERIVATION</span>
            </div>
            <h1 class="manual-title">The Encrypted Local Identity Vault</h1>
            <div class="manual-subtitle">Zero-knowledge identity storage, master password setup, profile creation, and key hygiene</div>
        </div>

        <div class="callout callout-info">
            <div class="callout-title">WHAT IS THE IDENTITY VAULT?</div>
            The <strong>Encrypted Identity Vault</strong> is a secure, client-side store built into the extension. It allows you to store your legal names, addresses, phone numbers, tax IDs, and employment history locally. The extension uses these stored credentials to autofill forms. <strong>Crucially, your vault data is never sent to Gemini or any cloud server.</strong> Gemini only receives temporary surrogate tokens (e.g. <code>[SURROGATE_NAME_1]</code>), and the extension locally maps them back to real values when filling the DOM.
        </div>

        <div class="section-title">
            <span>1. Vault Security & Cryptographic Specifications</span>
            <span class="sec-tag">ZERO-KNOWLEDGE ARCHITECTURE</span>
        </div>

        <div class="grid-3">
            <div class="card">
                <div class="card-header">🔐 Key Derivation</div>
                <p style="font-size: 7.4pt; margin-bottom: 2px;"><strong>PBKDF2 with SHA-256</strong></p>
                <div style="font-size: 7.2pt; color: #475569;">100,000 iterations with a cryptographically secure random 16-byte salt prevents brute-force rainbow table attacks.</div>
            </div>
            <div class="card">
                <div class="card-header">🛡️ Cipher Algorithm</div>
                <p style="font-size: 7.4pt; margin-bottom: 2px;"><strong>AES-256-GCM Authenticated</strong></p>
                <div style="font-size: 7.2pt; color: #475569;">Provides both confidentiality and data integrity; any tampering with stored ciphertext causes decryption to fail safely.</div>
            </div>
            <div class="card">
                <div class="card-header">🚫 Zero-Egress Storage</div>
                <p style="font-size: 7.4pt; margin-bottom: 2px;"><strong>Chrome Storage Local</strong></p>
                <div style="font-size: 7.2pt; color: #475569;">Data is isolated to the extension's sandbox. External web pages and malicious scripts cannot access or read vault keys.</div>
            </div>
        </div>

        <div class="section-title">
            <span>2. Step-by-Step: Initializing & Unlocking Your Vault</span>
            <span class="sec-tag">OPERATOR INSTRUCTIONS</span>
        </div>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge dark">01</div>
                <div class="step-content">
                    <div class="step-title">Open Extension & Navigate to Vault Tab</div>
                    <div class="step-desc">Click the Privacy Vision Agent toolbar shield icon. In the bottom navigation bar, click the <strong>Vault</strong> tab.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">02</div>
                <div class="step-content">
                    <div class="step-title">Set Your Master Password (First-Time Setup)</div>
                    <div class="step-desc">Enter a strong Master Password. Confirm the password and click <strong>"Create Encrypted Vault"</strong>. <em>(Note: There is no cloud password recovery. If forgotten, the vault must be reset).</em></div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">03</div>
                <div class="step-content">
                    <div class="step-title">Unlock Vault for Active Session</div>
                    <div class="step-desc">On subsequent browser launches, enter your Master Password and click <strong>"Unlock Vault"</strong>. The status badge will change to a green <code>VAULT UNLOCKED</code> indicator.</div>
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>3. Step-by-Step: Adding & Managing Identity Profiles</span>
            <span class="sec-tag">PROFILE MANAGEMENT</span>
        </div>

        <p>You can create multiple distinct profiles (e.g. <em>"Personal Identity"</em>, <em>"Corporate Work"</em>, <em>"Freelance Invoicing"</em>) to suit different form-filling contexts:</p>

        <table>
            <thead>
                <tr>
                    <th style="width: 25%;">Profile Field Name</th>
                    <th style="width: 35%;">Typical Usage & Matching</th>
                    <th style="width: 40%;">Privacy Surrogate Token</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><code>Full Name / First / Last</code></td>
                    <td>Candidate name, applicant name, legal name inputs.</td>
                    <td><code>[SURROGATE_NAME_1]</code> &bull; <code>[SURROGATE_FIRSTNAME]</code></td>
                </tr>
                <tr>
                    <td><code>Email Address</code></td>
                    <td>Login forms, contact fields, notifications.</td>
                    <td><code>[SURROGATE_EMAIL_1]</code> (e.g. <code>user1@example.com</code>)</td>
                </tr>
                <tr>
                    <td><code>Phone Number</code></td>
                    <td>Mobile number, daytime contact, country code.</td>
                    <td><code>[SURROGATE_PHONE_1]</code> (e.g. <code>+1-555-0199</code>)</td>
                </tr>
                <tr>
                    <td><code>Street Address & City</code></td>
                    <td>Billing address, shipping destination, home location.</td>
                    <td><code>[SURROGATE_ADDR_1]</code> &bull; <code>[SURROGATE_CITY_1]</code></td>
                </tr>
                <tr>
                    <td><code>SSN / National Tax ID</code></td>
                    <td>Government KYC, banking portals, tax forms.</td>
                    <td><code>[SURROGATE_GOVT_ID]</code> (Redacted from LLM)</td>
                </tr>
                <tr>
                    <td><code>Job Title & Company</code></td>
                    <td>Professional applications, vendor onboarding.</td>
                    <td><code>[SURROGATE_ORG_1]</code> &bull; <code>[SURROGATE_TITLE]</code></td>
                </tr>
            </tbody>
        </table>

        <div class="callout callout-danger" style="margin-top: 6px;">
            <div class="callout-title">SECURITY BEST PRACTICE: LOCKING THE VAULT</div>
            When stepping away from your workstation, click the <strong>"Lock Vault"</strong> button at the top of the Vault view. This purges the decrypted AES key from active memory. The extension will require the master password before performing any subsequent autofill operations.
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 3: Encrypted Local Identity Vault &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 4 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 4</span>
                <span class="badge badge-success">FORM AUTOMATION</span>
                <span class="badge badge-purple">PRE-FLIGHT INSPECTOR</span>
                <span class="badge">SURROGATE MAPPING</span>
            </div>
            <h1 class="manual-title">Autonomous Form Filling & Pre-Flight Redaction</h1>
            <div class="manual-subtitle">Zero-knowledge form automation, field analysis, side-by-side audit, and DOM autofill</div>
        </div>

        <div class="callout callout-info">
            <div class="callout-title">HOW AUTONOMOUS FORM FILLING WORKS</div>
            Filling out lengthy forms (such as job applications, government portals, or insurance claims) often forces users to copy-paste personal credentials. Privacy Vision Agent automates this: it scans the page DOM, sends a <strong>fully redacted structural skeleton</strong> to Gemini 2.5 Flash Lite to identify which profile fields match each input box, and presents a <strong>Pre-Flight Redaction Inspector</strong> for your approval before writing values into the page.
        </div>

        <div class="section-title">
            <span>1. Step-by-Step Operator Workflow</span>
            <span class="sec-tag">EXECUTION STEPS</span>
        </div>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge">01</div>
                <div class="step-content">
                    <div class="step-title">Navigate to Target Web Form</div>
                    <div class="step-desc">Open any web application, registration portal, or checkout page (e.g. Workday, Greenhouse, government portal). Ensure the form fields are visible.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">02</div>
                <div class="step-content">
                    <div class="step-title">Open Extension & Select "Form Filler" Tab</div>
                    <div class="step-desc">Click the Privacy Vision Agent icon in your toolbar. The default landing tab is <strong>Form Filler</strong>. Verify your vault is unlocked.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">03</div>
                <div class="step-content">
                    <div class="step-title">Select Desired Identity Profile</div>
                    <div class="step-desc">Choose which profile to use from the <strong>Select Profile</strong> dropdown (e.g., <em>"Personal Identity"</em> or <em>"Work Profile"</em>).</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">04</div>
                <div class="step-content">
                    <div class="step-title">Click "Analyze & Fill Form"</div>
                    <div class="step-desc">The extension activates the DOM TreeWalker, sanitizes the form schema, dispatches the structural layout to Gemini, and matches fields in under 1.5 seconds.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">05</div>
                <div class="step-content">
                    <div class="step-title">Review the Pre-Flight Redaction Inspector Modal</div>
                    <div class="step-desc">Before any data touches the page, an audit modal appears showing exactly which fields were identified, which surrogate tokens were used, and what values will be filled.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">06</div>
                <div class="step-content">
                    <div class="step-title">Confirm & Apply Autofill to Page</div>
                    <div class="step-desc">Click <strong>"Apply Autofill"</strong>. The content script directly populates the input fields, dispatches HTML5 <code>input</code> and <code>change</code> events, and marks filled fields.</div>
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>2. The Pre-Flight Redaction Inspector: Side-by-Side Audit</span>
            <span class="sec-tag">ZERO-TRUST VERIFICATION</span>
        </div>

        <div class="ui-mock">
            <div class="ui-mock-bar">
                <span>🛡️ PRE-FLIGHT REDACTION INSPECTOR &bull; AUDIT DIALOG</span>
                <span>STATUS: 0 RAW CREDENTIALS LEAKED</span>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-family: 'JetBrains Mono', monospace; font-size: 7pt;">
                <div style="background: #1e293b; padding: 6px; border-radius: 4px; border: 1px solid #334155;">
                    <div style="color: #f87171; font-weight: 700; margin-bottom: 3px;">[OUTBOUND] Scrubbed Cloud Payload:</div>
                    <div>&lt;input name="fname" label="Legal First Name"&gt; &rarr; <strong>[SURROGATE_NAME_1]</strong></div>
                    <div>&lt;input name="email" label="Contact Email"&gt; &rarr; <strong>[SURROGATE_EMAIL_1]</strong></div>
                    <div>&lt;input name="ssn" label="Social Security"&gt; &rarr; <strong>[REDACTED_SENSITIVE_ID]</strong></div>
                </div>
                <div style="background: #1e293b; padding: 6px; border-radius: 4px; border: 1px solid #334155;">
                    <div style="color: #4ade80; font-weight: 700; margin-bottom: 3px;">[LOCAL DOM] Client-Side Injection:</div>
                    <div>[SURROGATE_NAME_1] &rarr; Injected: <em>Johnathan Doe</em></div>
                    <div>[SURROGATE_EMAIL_1] &rarr; Injected: <em>john.doe@company.org</em></div>
                    <div>[REDACTED_SENSITIVE_ID] &rarr; Injected: <em>***-**-6789</em></div>
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>3. Supported Input Types & Dynamic Frameworks</span>
            <span class="sec-tag">FIELD COMPATIBILITY</span>
        </div>

        <div class="grid-3">
            <div class="card">
                <div class="card-header">📝 Standard Inputs</div>
                <div style="font-size: 7.2pt; color: #475569;">Text, Email, Tel, Number, Date, URL, and Multiline <code>&lt;textarea&gt;</code> elements with standard DOM bindings.</div>
            </div>
            <div class="card">
                <div class="card-header">🔘 Selects & Radios</div>
                <div style="font-size: 7.2pt; color: #475569;">Drop-downs (State, Country, Prefix), radio groups, and boolean consent checkboxes with automatic value fuzzy-matching.</div>
            </div>
            <div class="card">
                <div class="card-header">⚡ React / Angular / Vue</div>
                <div style="font-size: 7.2pt; color: #475569;">Fires native JavaScript property setters (<code>Object.getOwnPropertyDescriptor</code>) to ensure modern SPAs detect state changes.</div>
            </div>
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 4: Autonomous Form Filling &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 5 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 5</span>
                <span class="badge badge-purple">SUMMARIZATION & QUERY</span>
                <span class="badge badge-success">ZERO-LEAK SUMMARIES</span>
                <span class="badge">DOM PRIVACY SCRUBBER</span>
            </div>
            <h1 class="manual-title">Context-Aware Summarization & Page Querying</h1>
            <div class="manual-subtitle">Summarizing enterprise portals, legal agreements, and medical files without cloud data leakage</div>
        </div>

        <div class="callout callout-info">
            <div class="callout-title">SAFE PAGE ANALYSIS WITHOUT DATA COMPROMISE</div>
            Modern professionals frequently need LLMs to summarize lengthy web pages, compliance documents, or customer tickets. However, pasting internal pages into ChatGPT or public Gemini violates privacy regulations (GDPR, HIPAA, SOC 2). Privacy Vision Agent enables <strong>Zero-Leak Summarization</strong>: it strips all PII on-device before the text leaves your machine.
        </div>

        <div class="section-title">
            <span>1. Step-by-Step Summarization Guide</span>
            <span class="sec-tag">USER WORKFLOW</span>
        </div>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge purple">01</div>
                <div class="step-content">
                    <div class="step-title">Open Target Web Page in Browser</div>
                    <div class="step-desc">Navigate to the article, legal contract, terms of service, medical summary, or customer portal you wish to analyze.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge purple">02</div>
                <div class="step-content">
                    <div class="step-title">Open Extension & Select "Summarize & Query" Tab</div>
                    <div class="step-desc">Click the Privacy Vision Agent icon in the Chrome toolbar and click the <strong>Summarize & Query</strong> navigation tab.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge purple">03</div>
                <div class="step-content">
                    <div class="step-title">Select Summarization Mode or Enter Custom Query</div>
                    <div class="step-desc">Choose from predefined templates (<em>Executive Bulletins</em>, <em>Privacy & Risk Analysis</em>, <em>Key Takeaways</em>) or type a freeform prompt (e.g. <em>"What are the cancellation penalties in Section 4?"</em>).</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge purple">04</div>
                <div class="step-content">
                    <div class="step-title">Click "Sanitize & Summarize"</div>
                    <div class="step-desc">The on-device sanitization engine parses the visible DOM text, strips PII, transmits the scrubbed context to Gemini 2.5 Flash Lite, and renders the result in formatted Markdown.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">05</div>
                <div class="step-content">
                    <div class="step-title">Inspect Redacted Text & Copy Result</div>
                    <div class="step-desc">Click <strong>"View Redacted Text"</strong> to independently audit the exact payload sent to Gemini. Click <strong>"Copy to Clipboard"</strong> to copy the summary.</div>
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>2. The 4-Stage On-Device Sanitization Pipeline</span>
            <span class="sec-tag">TECHNICAL SCRUBBING ENGINE</span>
        </div>

        <div class="grid-2">
            <div class="card">
                <div class="card-header">🧹 Stage 1: Semantic DOM Extraction</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 2px;">The content script uses a standard <code>TreeWalker</code> to gather visible text nodes. Script tags, inline styles, invisible tracking iframes, and hidden input fields are completely excluded.</p>
                <div style="font-size: 7pt; color: #64748b;">Result: Clean document text stripped of HTML noise.</div>
            </div>
            <div class="card">
                <div class="card-header">🛡️ Stage 2: Dual Regex & Entity Redaction</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 2px;">Pre-flight regular expressions scrub social security numbers, credit cards, email addresses, phone numbers, and IP addresses, replacing them with formatted surrogate tokens.</p>
                <div style="font-size: 7pt; color: #64748b;">Result: 100% of structured PII redacted deterministically.</div>
            </div>
            <div class="card">
                <div class="card-header">🧠 Stage 3: Lightweight AI Token Redaction</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 2px;">When local NER is enabled, candidate text nodes pass through the on-device BERT token classifier (<code>models/dom</code>) to scrub unstructured person names and physical locations.</p>
                <div style="font-size: 7pt; color: #64748b;">Result: Contextual names replaced by <code>[REDACTED_NAME]</code>.</div>
            </div>
            <div class="card">
                <div class="card-header">⚡ Stage 4: Cloud Multimodal Synthesis</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 2px;">Only the sanitised text payload is sent to Gemini 2.5 Flash Lite via the local FastAPI backend, providing lightning-fast answers with zero privacy liability.</p>
                <div style="font-size: 7pt; color: #64748b;">Result: High-fidelity reasoning with guaranteed confidentiality.</div>
            </div>
        </div>

        <div class="section-title">
            <span>3. Summary Output Modes Comparison</span>
            <span class="sec-tag">OPERATIONAL TEMPLATES</span>
        </div>

        <table>
            <thead>
                <tr>
                    <th style="width: 25%;">Template Mode</th>
                    <th style="width: 45%;">System Prompt Objective</th>
                    <th style="width: 30%;">Recommended Use Case</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>Executive Bulletins</strong></td>
                    <td>Generates 3–5 high-impact bullet points focusing on decisions, metrics, and actionable conclusions.</td>
                    <td>Board papers, quarterly earnings, lengthy email threads, news articles.</td>
                </tr>
                <tr>
                    <td><strong>Privacy & Risk Analysis</strong></td>
                    <td>Audits page text for data collection clauses, third-party trackers, liability waivers, and auto-renewal traps.</td>
                    <td>Terms of Service, Privacy Policies, Vendor SLAs, SaaS agreements.</td>
                </tr>
                <tr>
                    <td><strong>Key Takeaways & FAQ</strong></td>
                    <td>Extracts the top 5 core lessons plus an automated 3-question FAQ for fast learning.</td>
                    <td>Technical documentation, research papers, compliance manuals.</td>
                </tr>
            </tbody>
        </table>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 5: Context-Aware Summarization &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 6 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 6</span>
                <span class="badge badge-success">KEYBOARD GUARD: ALT+G</span>
                <span class="badge badge-dark">SCREENSHOT REDACTION</span>
                <span class="badge badge-purple">SHAPE DETECTION API</span>
            </div>
            <h1 class="manual-title">Chrome Gemini Guard (Alt+G) & Screenshot Redaction</h1>
            <div class="manual-subtitle">Instant on-page AI prompts with prompt scrubbing and automated screenshot face/text masking</div>
        </div>

        <div class="section-title">
            <span>1. Chrome Integrated Gemini Guard (Keyboard Shortcut: Alt+G)</span>
            <span class="sec-tag">IN-PAGE AI ASSISTANT</span>
        </div>

        <p>
            The <strong>Chrome Integrated Gemini Guard</strong> provides instant AI assistance directly inside your current browser tab without needing to open the popup or switch windows. Pressing <kbd>Alt</kbd> + <kbd>G</kbd> opens a floating privacy-guarded prompt bar at the top of the webpage.
        </p>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge">01</div>
                <div class="step-content">
                    <div class="step-title">Trigger the On-Page Guard: Press <kbd>Alt</kbd> + <kbd>G</kbd></div>
                    <div class="step-desc">On any active webpage, press <kbd>Alt</kbd> + <kbd>G</kbd>. A sleek, dark glassmorphic Prompt Bar will glide down from the top-center of the viewport.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">02</div>
                <div class="step-content">
                    <div class="step-title">Type Your Question or Instruction</div>
                    <div class="step-desc">Enter your question (e.g. <em>"Summarize the main requirements of this RFP"</em> or <em>"Explain the penalty clause in Section 3"</em>).</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">03</div>
                <div class="step-content">
                    <div class="step-title">Automatic In-Flight Prompt Scrubbing</div>
                    <div class="step-desc">Before your prompt is sent, the content script's client-side regex guard instantly scrubs any inadvertent emails, phone numbers, or credit cards from your prompt text.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">04</div>
                <div class="step-content">
                    <div class="step-title">Read Streamed Response & Copy / Dismiss</div>
                    <div class="step-desc">The AI answer streams into an on-page floating card. Press <kbd>Esc</kbd> to dismiss or click <strong>Copy</strong> to copy the output.</div>
                </div>
            </div>
        </div>

        <div class="ui-mock" style="margin: 8px 0;">
            <div class="ui-mock-bar">
                <span>⚡ IN-PAGE PRIVACY PROMPT BAR &bull; TRIGGERED VIA ALT+G</span>
                <span>ESC TO CLOSE</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="color: #38bdf8; font-weight: 700;">Prompt &gt;</span>
                <span style="color: #f8fafc; font-family: 'JetBrains Mono', monospace;">Explain the payment terms for client user@example.com</span>
                <span style="background: #047857; color: #ecfdf5; padding: 1px 6px; border-radius: 4px; font-size: 6.5pt; margin-left: auto;">EMAIL SCRUBBED &rarr; [SURROGATE_EMAIL_1]</span>
            </div>
        </div>

        <div class="section-title">
            <span>2. Screenshot Redaction & Multi-Region Vision Shield</span>
            <span class="sec-tag">VISUAL PRIVACY</span>
        </div>

        <p>
            Sharing screenshots of web applications (for Jira bug tickets, Slack discussions, or client presentations) frequently risks accidental exposure of employee avatars, user faces, or confidential account numbers. Privacy Vision Agent includes an automated <strong>Screenshot Vision Shield</strong>:
        </p>

        <div class="grid-2">
            <div class="card">
                <div class="card-header">👤 Native Shape Detection FaceDetector</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 3px;">Leverages Chromium's high-performance hardware-accelerated <code>window.FaceDetector</code> to instantly identify human faces, employee profile pictures, and webcam thumbnails.</p>
                <div style="font-size: 7pt; color: #047857; font-weight: 600;">✓ Renders automated gaussian blur/pixelation box over all detected faces.</div>
            </div>
            <div class="card">
                <div class="card-header">📄 Universal Chromaticity Text Shield</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 3px;">Scans visual contrast clusters across the captured viewport to identify high-density text zones, credit card number bars, and financial account balance widgets.</p>
                <div style="font-size: 7pt; color: #047857; font-weight: 600;">✓ Masks sensitive bounding regions with solid privacy overlays.</div>
            </div>
        </div>

        <div class="step-container" style="margin-top: 6px;">
            <div class="step-card">
                <div class="step-badge dark">01</div>
                <div class="step-content">
                    <div class="step-title">Click "Capture & Redact Screenshot" in Popup</div>
                    <div class="step-desc">The extension captures the active tab visible viewport via Chrome's <code>captureVisibleTab</code> API into an off-screen HTML5 Canvas.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">02</div>
                <div class="step-content">
                    <div class="step-title">Client-Side Canvas Masking Applied Locally</div>
                    <div class="step-desc">FaceDetector and chromaticity bounding boxes are drawn directly onto the canvas in browser memory. No raw screenshot ever leaves the machine.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">03</div>
                <div class="step-content">
                    <div class="step-title">Save or Copy Redacted Screenshot</div>
                    <div class="step-desc">Download the safe, redacted PNG with 1 click. You can freely attach it to tickets, emails, or chat channels with zero leakage risk.</div>
                </div>
            </div>
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 6: Gemini Guard (Alt+G) & Screenshot Redaction &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 7 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 7</span>
                <span class="badge badge-dark">SETTINGS & CONFIGURATION</span>
                <span class="badge badge-success">MODEL SELECTION</span>
                <span class="badge badge-purple">LOCAL AUDIT LOGS</span>
            </div>
            <h1 class="manual-title">Extension Settings, Model Selection & Privacy Auditing</h1>
            <div class="manual-subtitle">Server connection configuration, hybrid vs. offline engine selection, and verification procedures</div>
        </div>

        <div class="section-title">
            <span>1. Configuring Extension Settings</span>
            <span class="sec-tag">SETTINGS TAB</span>
        </div>

        <p>
            Click the <strong>Settings</strong> tab (`#nav-btn-settings`) in the extension popup to customize your environment:
        </p>

        <div class="grid-2">
            <div class="card">
                <div class="card-header">🔌 Backend Server URL</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 4px;">Configures the endpoint where the FastAPI server is reachable. Defaults to <code>http://127.0.0.1:8000</code>.</p>
                <div class="callout callout-info" style="padding: 4px 6px; margin: 0; font-size: 7pt;">
                    <strong>Port Fallback:</strong> If another process is using port 8000, update this to <code>http://127.0.0.1:8001</code>.
                </div>
            </div>
            <div class="card">
                <div class="card-header">📡 Live Connection Status</div>
                <p style="font-size: 7.3pt; color: #334155; margin-bottom: 4px;">Shows real-time connection status with the backend server via an automated ping check.</p>
                <div style="font-size: 7.2pt;">
                    <span class="badge badge-success">ONLINE</span> Connected to Gemini 2.5 Flash Lite<br>
                    <span class="badge badge-danger">OFFLINE</span> Backend unreachable (see Troubleshooting)
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>2. Choosing Your AI Processing Engine</span>
            <span class="sec-tag">HYBRID VS. 100% OFFLINE</span>
        </div>

        <div class="grid-2">
            <div class="card" style="border-top: 3px solid #2563eb;">
                <div class="card-header">☁️ Hybrid Cloud Mode (Default & Recommended)</div>
                <p style="font-size: 7.4pt; color: #334155; margin-bottom: 4px;">
                    <strong>Model:</strong> Google Gemini 2.5 Flash Lite via FastAPI.<br>
                    <strong>How it works:</strong> All DOM structures and text are sanitized on your computer. Only 100% scrubbed, surrogate-tokenized payloads are sent to Gemini.
                </p>
                <div style="font-size: 7.2pt; color: #047857; font-weight: 600;">
                    ✓ Ultra-fast response times (&lt; 1.2s)<br>
                    ✓ Deep reasoning on complex multi-page forms<br>
                    ✓ Zero PII transmission to cloud
                </div>
            </div>
            <div class="card" style="border-top: 3px solid #059669;">
                <div class="card-header">💻 Local On-Device Mode (Air-Gapped / Offline)</div>
                <p style="font-size: 7.4pt; color: #334155; margin-bottom: 4px;">
                    <strong>Model:</strong> Transformers.js + WebAssembly + BERT NER.<br>
                    <strong>How it works:</strong> Executes local ONNX neural network weights directly inside your Chrome browser via WebAssembly SIMD.
                </p>
                <div style="font-size: 7.2pt; color: #047857; font-weight: 600;">
                    ✓ Works 100% offline without internet connection<br>
                    ✓ Zero network packets leave your computer<br>
                    ✓ Ideal for classified or strictly air-gapped environments
                </div>
            </div>
        </div>

        <div class="section-title">
            <span>3. How to Perform an Independent Privacy Audit</span>
            <span class="sec-tag">VERIFICATION PROCEDURES</span>
        </div>

        <p>You do not need to take our word that no PII is transmitted. You can independently verify zero-knowledge protection in 30 seconds using Chrome DevTools:</p>

        <div class="step-container">
            <div class="step-card">
                <div class="step-badge dark">01</div>
                <div class="step-content">
                    <div class="step-title">Open Chrome Developer Tools</div>
                    <div class="step-desc">On any webpage where you plan to use Privacy Vision Agent, press <kbd>F12</kbd> or <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>I</kbd> and navigate to the <strong>Network</strong> tab.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">02</div>
                <div class="step-content">
                    <div class="step-title">Filter by "127.0.0.1" or "api"</div>
                    <div class="step-desc">In the Network filter box, type <code>127.0.0.1</code> to isolate network requests flowing between the extension and the local backend server.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge dark">03</div>
                <div class="step-content">
                    <div class="step-title">Trigger "Analyze & Fill Form" or "Sanitize & Summarize"</div>
                    <div class="step-desc">Execute an autofill or summarization operation from the extension popup.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge emerald">04</div>
                <div class="step-content">
                    <div class="step-title">Inspect the Outgoing Request Payload</div>
                    <div class="step-desc">Click the <code>/sanitize-and-query</code> or <code>/analyze-form</code> request. Inspect the <strong>Payload</strong> tab. You will confirm with 100% certainty that your real name, email, and credentials <strong>never appear in the payload</strong>; only surrogate tokens like <code>[SURROGATE_NAME_1]</code> are present.</div>
                </div>
            </div>
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 7: Settings & Privacy Auditing &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

    <!-- ========================================== PAGE 8 ========================================== -->
    <div class="section-page">
        <div class="manual-header">
            <div class="badge-row">
                <span class="badge">SECTION 8</span>
                <span class="badge badge-danger">TROUBLESHOOTING</span>
                <span class="badge badge-dark">FAQ</span>
                <span class="badge badge-success">OPERATOR CHECKLIST</span>
            </div>
            <h1 class="manual-title">Troubleshooting Matrix, FAQ & Operations Checklist</h1>
            <div class="manual-subtitle">Diagnostic solutions for common errors, frequently asked questions, and daily operations checklist</div>
        </div>

        <div class="section-title">
            <span>1. Troubleshooting Matrix</span>
            <span class="sec-tag">DIAGNOSTICS & RESOLUTION</span>
        </div>

        <table>
            <thead>
                <tr>
                    <th style="width: 25%;">Observed Symptom</th>
                    <th style="width: 35%;">Probable Root Cause</th>
                    <th style="width: 40%;">Step-by-Step Corrective Action</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>"Backend Server Offline"</strong> error in popup.</td>
                    <td>FastAPI backend is not running, or listening on a different port (e.g. 8001 due to port conflict).</td>
                    <td>Run <code>python server/main.py</code>. Check startup terminal log for the active port. Update the URL in Extension Settings if on port 8001.</td>
                </tr>
                <tr>
                    <td><strong>Autofill does not fill certain fields</strong> on a form.</td>
                    <td>Form uses custom non-standard canvas/shadow-DOM widgets or canvas controls.</td>
                    <td>Click the field manually and use Vault Quick-Copy, or submit the form structure for rule enhancement.</td>
                </tr>
                <tr>
                    <td><strong><kbd>Alt</kbd> + <kbd>G</kbd> does not trigger</strong> prompt bar on active tab.</td>
                    <td>Web page was open before extension was installed/reloaded, or page blocks keyboard events.</td>
                    <td>Refresh the active web page (<kbd>F5</kbd>). For Chrome internal URLs (<code>chrome://*</code>), content scripts are blocked by Chrome security.</td>
                </tr>
                <tr>
                    <td><strong>"Vault Locked / Master Password Required"</strong>.</td>
                    <td>Browser session restarted or vault locked manually.</td>
                    <td>Navigate to the <strong>Vault</strong> tab in the extension popup, enter your Master Password, and click <strong>"Unlock Vault"</strong>.</td>
                </tr>
                <tr>
                    <td><strong>Gemini API Error / 403 Forbidden</strong>.</td>
                    <td>Missing, expired, or rate-limited Google Gemini API key in <code>server/.env</code>.</td>
                    <td>Verify your key in <code>server/.env</code>: <code>GEMINI_API_KEY=AIzaSy...</code>. Ensure there are no surrounding quotes or whitespace.</td>
                </tr>
            </tbody>
        </table>

        <div class="section-title">
            <span>2. Frequently Asked Questions (FAQ)</span>
            <span class="sec-tag">KEY SECURITY QUESTIONS</span>
        </div>

        <div class="grid-2">
            <div class="card">
                <div class="card-header">❓ Can websites steal my Vault passwords?</div>
                <p style="font-size: 7.2pt; color: #334155; margin-bottom: 0;"><strong>No.</strong> Your Vault is stored in Chrome's isolated <code>chrome.storage.local</code> area. Content scripts run in an isolated world where web page JavaScript has zero access to extension storage APIs.</p>
            </div>
            <div class="card">
                <div class="card-header">❓ Does Google train on my sensitive data?</div>
                <p style="font-size: 7.2pt; color: #334155; margin-bottom: 0;"><strong>No.</strong> Google Gemini only ever receives surrogate tokens (e.g. <code>[SURROGATE_NAME_1]</code>). Your actual name, SSN, or phone number never reaches Google's servers.</p>
            </div>
            <div class="card">
                <div class="card-header">❓ What happens if my computer loses internet?</div>
                <p style="font-size: 7.2pt; color: #334155; margin-bottom: 0;">You can switch to <strong>Local On-Device Mode</strong> in Settings to use the bundled ONNX/BERT NER models which run 100% offline via WebAssembly.</p>
            </div>
            <div class="card">
                <div class="card-header">❓ How do I backup or transfer my Vault?</div>
                <p style="font-size: 7.2pt; color: #334155; margin-bottom: 0;">In the Vault tab, click <strong>"Export Encrypted Backup"</strong>. This saves an encrypted JSON file which can be safely imported on any machine running the extension.</p>
            </div>
        </div>

        <div class="section-title">
            <span>3. Daily Operational Checklist</span>
            <span class="sec-tag">STANDARD OPERATING PROCEDURE</span>
        </div>

        <div class="grid-3">
            <div class="card" style="border-left: 3px solid #2563eb;">
                <div class="card-header">1. Start of Session</div>
                <div style="font-size: 7.2pt; color: #334155;">
                    &bull; Start backend: <code>python server/main.py</code><br>
                    &bull; Open Chrome & check Extension icon<br>
                    &bull; Unlock Vault with Master Password
                </div>
            </div>
            <div class="card" style="border-left: 3px solid #059669;">
                <div class="card-header">2. Active Operation</div>
                <div style="font-size: 7.2pt; color: #334155;">
                    &bull; Form Fill: Review Pre-Flight audit modal<br>
                    &bull; Summaries: Verify 0 PII in redacted view<br>
                    &bull; In-Page: Use <kbd>Alt</kbd>+<kbd>G</kbd> for quick query
                </div>
            </div>
            <div class="card" style="border-left: 3px solid #dc2626;">
                <div class="card-header">3. End of Session</div>
                <div style="font-size: 7.2pt; color: #334155;">
                    &bull; Click <strong>"Lock Vault"</strong> in Vault tab<br>
                    &bull; Stop backend (optional): <kbd>Ctrl</kbd>+<kbd>C</kbd><br>
                    &bull; Encrypted storage remains safe
                </div>
            </div>
        </div>

        <div class="footer-note">
            <span>Privacy Vision Agent &bull; User Manual & Operating Guide (v5.0)</span>
            <span>Section 8: Troubleshooting, FAQ & Checklist &bull; Document ID: PVA-V5-USERMANUAL</span>
        </div>
    </div>

</body>
</html>
"""

    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[OK] Generated temporary HTML manual at: {output_html}")

    file_url = f"file:///{os.path.abspath(output_html).replace(os.sep, '/')}"
    cmd = [
        chrome_path,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={output_pdf}",
        file_url
    ]
    print(f"[INFO] Executing Chrome headless printing: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[ERROR] Printing failed: {res.stderr}")
        return False

    # Clean up temporary HTML build file so workspace remains completely clean
    if os.path.exists(output_html):
        try:
            os.remove(output_html)
            print(f"[OK] Cleaned up temporary HTML file: {output_html}")
        except Exception as e:
            print(f"[WARN] Could not remove temporary HTML file: {e}")

    if os.path.exists(output_pdf):
        doc = fitz.open(output_pdf)
        page_count = len(doc)
        size_kb = os.path.getsize(output_pdf) / 1024
        print(f"[SUCCESS] User Manual PDF created successfully! Pages: {page_count}, Size: {size_kb:.1f} KB")
        print(f"[PATH] {output_pdf}")
        for i, page in enumerate(doc):
            text = page.get_text()
            first_line = text.split('\n')[0] if text else '[EMPTY]'
            print(f"  - Page {i+1}: {len(text)} chars | Starts: {first_line[:60]}")
        return True
    else:
        print("[ERROR] PDF file not generated.")
        return False

if __name__ == "__main__":
    generate_user_manual()
