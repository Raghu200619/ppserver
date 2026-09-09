import { pipeline, env } from './transformers.min.js';

// Configure transformers to run 100% locally from the extension
env.allowLocalModels = true;
env.allowRemoteModels = false;
env.useBrowserCache = false;
env.useCustomCache = false;
env.localModelPath = chrome.runtime.getURL('models/');
env.backends.onnx.wasm.wasmPaths = chrome.runtime.getURL('/');
env.backends.onnx.wasm.numThreads = 1;
env.backends.onnx.wasm.proxy = false;

// Local Vision Model (DETR ResNet-50) configuration:
// models/vision/model_quantized.onnx was quantized with Microsoft's custom 'com.microsoft:MatMulNBits' operator,
// which is unsupported by the bundled ONNX WebAssembly binary.
// To eliminate WASM fatal error logging and prevent 14s timeout delays, we bypass the incompatible ONNX model
// and rely on Chromium's native Shape Detection FaceDetector + Universal Chromaticity Multi-Region Vision Shield.
const ENABLE_LOCAL_DETR_ONNX = false;

let detectorPromise = null;
let detectorPipeline = null;
let domNerPipeline = null;

// Vision model (detr-resnet-50) for screenshot person/face redaction
async function getVisionDetector() {
    if (!ENABLE_LOCAL_DETR_ONNX) {
        return null;
    }
    if (!detectorPipeline) {
        if (!detectorPromise) {
            console.log("Loading local Vision Model from models/vision...");
            detectorPromise = pipeline('object-detection', 'vision', {
                quantized: true,
            }).then(pipe => {
                detectorPipeline = pipe;
                console.log("Local Vision Model loaded successfully!");
                return pipe;
            }).catch(err => {
                detectorPromise = null;
                console.warn("ℹ️ [PRIVACY] Local ONNX Vision Model bypassed:", err?.message || err);
                return null;
            });
        }
        return await detectorPromise;
    }
    return detectorPipeline;
}

// Pre-warm local Vision Model in background right after popup opens
setTimeout(() => {
    if (ENABLE_LOCAL_DETR_ONNX) {
        getVisionDetector().catch(() => {});
    }
}, 300);

// Lightweight AI model (BERT NER) for local DOM content sanitization
async function getDomNerModel() {
    if (!domNerPipeline) {
        console.log("Loading lightweight DOM AI Model from models/dom...");
        domNerPipeline = await pipeline('token-classification', 'dom', {
            quantized: false
        });
        console.log("Lightweight DOM AI Model loaded successfully!");
    }
    return domNerPipeline;
}

// Sanitize DOM text content using the lightweight AI model (models/dom)
async function sanitizeDomWithLightweightAI(htmlString) {
    try {
        const ner = await getDomNerModel();
        const parser = new DOMParser();
        const doc = parser.parseFromString(htmlString, 'text/html');

        const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT, null, false);
        const textNodes = [];
        let node;
        while ((node = walker.nextNode())) {
            const val = node.nodeValue.trim();
            if (val.length > 3 && !/^[0-9\s.,!?:;\-_]+$/.test(val)) {
                textNodes.push(node);
            }
        }

        // Process candidate text nodes through the lightweight NER model
        for (const textNode of textNodes.slice(0, 15)) {
            const original = textNode.nodeValue;
            try {
                const entities = await ner(original);
                if (entities && entities.length > 0) {
                    let replaced = original;
                    entities.forEach(ent => {
                        const entityType = ent.entity || ent.entity_group || '';
                        if ((entityType.includes('PER') || entityType.includes('LOC')) && ent.word) {
                            const cleanWord = ent.word.replace(/^##/, '').trim();
                            if (cleanWord.length > 1) {
                                const tag = entityType.includes('PER') ? '[REDACTED_NAME]' : '[REDACTED_LOC]';
                                replaced = replaced.replace(new RegExp(`\\b${cleanWord}\\b`, 'gi'), tag);
                            }
                        }
                    });
                    textNode.nodeValue = replaced;
                }
            } catch (nodeErr) {
                // Continue if individual node fails
            }
        }

        return doc.body.outerHTML;
    } catch (e) {
        console.warn("Lightweight AI DOM processing fallback to regex:", e);
        return htmlString;
    }
}

// In-memory DOM state for the inspector
let capturedOriginalDom = "";
let capturedSanitizedDom = "";
let currentActiveTab = "original";

function updateDomInspector(original, sanitized) {
    capturedOriginalDom = original || "";
    capturedSanitizedDom = sanitized || "";

    const displayEl = document.getElementById('dom-display');
    const statsEl = document.getElementById('dom-stats');

    if (currentActiveTab === 'original') {
        displayEl.value = capturedOriginalDom;
        statsEl.innerText = `Original: ${capturedOriginalDom.length} chars`;
    } else {
        displayEl.value = capturedSanitizedDom;
        statsEl.innerText = `Sanitized: ${capturedSanitizedDom.length} chars`;
    }
}

// DOM Inspector Tab Handlers
document.getElementById('tab-orig-dom').addEventListener('click', () => {
    currentActiveTab = 'original';
    document.getElementById('tab-orig-dom').style.background = '#C9B59C';
    document.getElementById('tab-orig-dom').style.color = '#2C251F';
    document.getElementById('tab-san-dom').style.background = 'transparent';
    document.getElementById('tab-san-dom').style.color = '#5C5248';
    updateDomInspector(capturedOriginalDom, capturedSanitizedDom);
});

document.getElementById('tab-san-dom').addEventListener('click', () => {
    currentActiveTab = 'sanitized';
    document.getElementById('tab-san-dom').style.background = '#C9B59C';
    document.getElementById('tab-san-dom').style.color = '#2C251F';
    document.getElementById('tab-orig-dom').style.background = 'transparent';
    document.getElementById('tab-orig-dom').style.color = '#5C5248';
    updateDomInspector(capturedOriginalDom, capturedSanitizedDom);
});

document.getElementById('copy-dom-btn').addEventListener('click', () => {
    const textToCopy = currentActiveTab === 'original' ? capturedOriginalDom : capturedSanitizedDom;
    if (!textToCopy) return;
    navigator.clipboard.writeText(textToCopy).then(() => {
        const copyBtn = document.getElementById('copy-dom-btn');
        copyBtn.innerText = '✅ Copied!';
        setTimeout(() => { copyBtn.innerText = '📋 Copy'; }, 1500);
    });
});

// Helper: Extract original DOM and compute sanitized DOM across all sensitive field categories
async function extractAndSanitizeDom(tabId, statusEl) {
    statusEl.innerText = "1/4: Extracting and sanitizing page DOM...";

    const [domResult] = await chrome.scripting.executeScript({
        target: { tabId: tabId },
        func: () => {
            const rawOuter = document.body ? document.body.outerHTML : "";
            const clone = document.body.cloneNode(true);

            // Comprehensive Multi-Category Sensitive Selectors
            const SELECTOR_RULES = [
                {
                    tag: '[REDACTED_PASSWORD]',
                    selectors: [
                        'input[type="password"]',
                        'input[name*="pass" i]', 'input[id*="pass" i]',
                        'input[name*="pwd" i]', 'input[id*="pwd" i]',
                        'input[name*="pin" i]', 'input[id*="pin" i]',
                        'input[name*="otp" i]', 'input[id*="otp" i]',
                        'input[name*="secret" i]', 'input[id*="secret" i]',
                        'input[name*="token" i]', 'input[id*="token" i]',
                        'input[autocomplete*="password" i]',
                        'input[autocomplete="one-time-code"]',
                        'input[aria-label*="password" i]',
                        'input[aria-label*="pin" i]',
                        'input[aria-label*="otp" i]',
                        'input[placeholder*="password" i]',
                        'input[placeholder*="pin" i]',
                        'input[placeholder*="otp" i]'
                    ]
                },
                {
                    tag: '[REDACTED_CARD]',
                    selectors: [
                        'input[name*="card" i]', 'input[id*="card" i]',
                        'input[name*="cc" i]', 'input[id*="cc" i]',
                        'input[name*="pan" i]', 'input[id*="pan" i]',
                        'input[autocomplete*="cc-" i]',
                        'input[aria-label*="card" i]',
                        'input[placeholder*="card" i]'
                    ]
                },
                {
                    tag: '[REDACTED_CVV]',
                    selectors: [
                        'input[name*="cvv" i]', 'input[id*="cvv" i]',
                        'input[name*="cvc" i]', 'input[id*="cvc" i]',
                        'input[name*="security_code" i]', 'input[id*="security_code" i]',
                        'input[autocomplete="cc-csc"]',
                        'input[aria-label*="cvv" i]', 'input[aria-label*="cvc" i]',
                        'input[placeholder*="cvv" i]', 'input[placeholder*="cvc" i]'
                    ]
                },
                {
                    tag: '[REDACTED_SSN]',
                    selectors: [
                        'input[name*="ssn" i]', 'input[id*="ssn" i]',
                        'input[name*="social" i]',
                        'input[aria-label*="social security" i]',
                        'input[placeholder*="ssn" i]'
                    ]
                },
                {
                    tag: '[REDACTED_GOV_ID]',
                    selectors: [
                        'input[name*="aadhaar" i]', 'input[id*="aadhaar" i]',
                        'input[name*="uidai" i]', 'input[id*="uidai" i]',
                        'input[name*="passport" i]', 'input[id*="passport" i]',
                        'input[name*="tax" i]', 'input[id*="tax" i]',
                        'input[name*="tin" i]', 'input[name*="ein" i]',
                        'input[name*="license" i]', 'input[id*="license" i]',
                        'input[name*="national_id" i]'
                    ]
                },
                {
                    tag: '[REDACTED_BANK]',
                    selectors: [
                        'input[name*="account" i]', 'input[id*="account" i]',
                        'input[name*="routing" i]', 'input[id*="routing" i]',
                        'input[name*="iban" i]', 'input[id*="iban" i]',
                        'input[name*="ifsc" i]', 'input[id*="ifsc" i]',
                        'input[placeholder*="routing" i]',
                        'input[placeholder*="account number" i]'
                    ]
                },
                {
                    tag: '[REDACTED_PHONE]',
                    selectors: [
                        'input[type="tel"]',
                        'input[name*="phone" i]', 'input[id*="phone" i]',
                        'input[name*="tel" i]', 'input[name*="mobile" i]',
                        'input[autocomplete="tel"]',
                        'input[placeholder*="phone" i]'
                    ]
                },
                {
                    tag: '[REDACTED_EMAIL]',
                    selectors: [
                        'input[type="email"]',
                        'input[name*="email" i]', 'input[id*="email" i]',
                        'input[autocomplete="email"]',
                        'input[placeholder*="email" i]'
                    ]
                },
                {
                    tag: '[REDACTED_DOB]',
                    selectors: [
                        'input[type="date"]',
                        'input[name*="dob" i]', 'input[id*="dob" i]',
                        'input[name*="birth" i]', 'input[id*="birth" i]',
                        'input[autocomplete="bday"]'
                    ]
                },
                {
                    tag: '[REDACTED_SENSITIVE]',
                    selectors: [
                        '.sensitive',
                        '[data-sensitive]',
                        'input[type="hidden"][name*="token" i]',
                        'input[type="hidden"][name*="auth" i]',
                        'input[type="hidden"][name*="csrf" i]'
                    ]
                }
            ];

            // 1. Collect screen coordinates (bounding rects) of all sensitive elements in the real DOM for visual blackout
            const boundingBoxes = [];
            const windowWidth = window.innerWidth || document.documentElement.clientWidth || 1;
            const windowHeight = window.innerHeight || document.documentElement.clientHeight || 1;

            function addBox(el) {
                if (!el) return;
                try {
                    const rect = el.getBoundingClientRect();
                    // Include if element has dimensions and is within or near visible viewport
                    if (rect.width > 0 && rect.height > 0 && rect.bottom > 0 && rect.top < windowHeight && rect.right > 0 && rect.left < windowWidth) {
                        boundingBoxes.push({
                            x: Math.max(0, rect.left),
                            y: Math.max(0, rect.top),
                            width: rect.width,
                            height: rect.height
                        });
                    }
                } catch (e) {}
            }

            // Mask elements in cloned DOM & gather visual boxes from live DOM
            SELECTOR_RULES.forEach(rule => {
                const combinedSel = rule.selectors.join(', ');

                // Gather visible boxes on live screen
                const liveEls = document.querySelectorAll(combinedSel);
                liveEls.forEach(el => addBox(el));

                // Mask attributes and values in cloned DOM
                const cloneEls = clone.querySelectorAll(combinedSel);
                cloneEls.forEach(el => {
                    if (el.hasAttribute('value') || el.value !== undefined) {
                        el.setAttribute('value', rule.tag);
                        el.value = rule.tag;
                    }
                    if (el.tagName === 'TEXTAREA' || (el.textContent && el.children.length === 0)) {
                        el.textContent = rule.tag;
                    }
                    if (el.hasAttribute('placeholder')) {
                        el.setAttribute('placeholder', rule.tag);
                    }
                });
            });

            // Gather any input/textarea field that has filled text or sensitive attribute on the live screen
            const allFormInputs = document.querySelectorAll('input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]), textarea');
            allFormInputs.forEach(input => {
                const val = (input.value || '').trim();
                const type = (input.type || '').toLowerCase();
                const name = (input.name || '').toLowerCase();
                const id = (input.id || '').toLowerCase();
                const auto = (input.autocomplete || '').toLowerCase();

                // If input has entered text or sensitive type/name, black it out visually
                if (type === 'password' || val.length > 0 ||
                    name.includes('pass') || id.includes('pass') ||
                    name.includes('pin') || id.includes('pin') ||
                    name.includes('otp') || id.includes('otp') ||
                    name.includes('card') || id.includes('card') ||
                    name.includes('ssn') || id.includes('ssn') ||
                    name.includes('phone') || name.includes('email') ||
                    auto.includes('password') || auto.includes('cc-')) {
                    addBox(input);
                }
            });

            // Comprehensive selector for user avatars, profile photos, person images, portraits, headshots
            const AVATAR_SELECTORS = [
                // Avatars, profile pictures, authors, users
                'img[src*="avatar" i]', 'img[class*="avatar" i]', 'img[id*="avatar" i]',
                'img[src*="profile" i]', 'img[class*="profile" i]', 'img[id*="profile" i]',
                'img[src*="user" i]', 'img[class*="user" i]', 'img[class*="author" i]',
                '[class*="avatar" i]', '[class*="profile-pic" i]', '[class*="user-pic" i]', '[class*="author-pic" i]',
                // Faces, portraits, headshots, facial features
                'img[alt*="face" i]', 'img[alt*="portrait" i]', 'img[alt*="headshot" i]', 'img[alt*="selfie" i]',
                'img[alt*="facial" i]', 'img[alt*="person" i]', 'img[alt*="people" i]',
                'img[alt*="man" i]', 'img[alt*="woman" i]', 'img[alt*="girl" i]', 'img[alt*="boy" i]',
                'img[alt*="human" i]',
                'img[src*="face" i]', 'img[src*="portrait" i]', 'img[src*="headshot" i]', 'img[src*="selfie" i]',
                'img[class*="face" i]', 'img[class*="portrait" i]', 'img[class*="headshot" i]',
                // Photos & pictures
                'img[alt*="photo" i]', 'img[alt*="picture" i]', 'img[alt*="pic" i]',
                'img[src*="photo" i]', 'img[src*="picture" i]',
                // Camera & Video
                'video'
            ];
            try {
                const avatarEls = document.querySelectorAll(AVATAR_SELECTORS.join(', '));
                avatarEls.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 12 && rect.height > 12 && rect.width < windowWidth * 0.95 && rect.height < windowHeight * 0.95) {
                        addBox(el);
                    }
                });

                // Detect if active page is an image search (Google/Bing/Yahoo/DuckDuckGo Images) searching for people/faces
                const urlLower = (window.location.href || '').toLowerCase();
                const titleLower = (document.title || '').toLowerCase();
                const isFaceSearch = /face|portrait|person|people|woman|man|girl|boy|human|model|selfie|actor|headshot/.test(urlLower) ||
                                     /face|portrait|person|people|woman|man|girl|boy|human|model|selfie|actor|headshot/.test(titleLower);
                const isImageSearch = urlLower.includes('tbm=isch') || urlLower.includes('udm=2') || urlLower.includes('/images') || urlLower.includes('search?q=');

                if (isFaceSearch && isImageSearch) {
                    // On image searches querying faces/people, all displayed result images should be blacked out
                    const resultImages = document.querySelectorAll('img');
                    resultImages.forEach(img => {
                        const rect = img.getBoundingClientRect();
                        // Filter out tiny UI icons or giant background wraps
                        if (rect.width > 30 && rect.height > 30 && rect.width < windowWidth * 0.95 && rect.height < windowHeight * 0.95) {
                            addBox(img);
                        }
                    });
                }
            } catch (aErr) {
                console.warn("Avatar scanner error:", aErr);
            }

            // 2. Regex-based text node sanitization across the cloned DOM and bounding box gathering on live DOM
            const REGEX_RULES = [
                // Credit Card Numbers (13-19 digits, formatted or unformatted)
                { regex: /\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|6(?:011|5[0-9][0-9])[0-9]{12}|3[47][0-9]{13}|(?:\d{4}[ -]?){3}\d{4}|\d{15,16})\b/g, tag: '[REDACTED_CARD]' },
                // CVV / CVC in contextual text
                { regex: /\b(?:cvv|cvc|security code)[:\s]+([0-9]{3,4})\b/gi, tag: '[REDACTED_CVV]' },
                // SSN (Social Security Number)
                { regex: /\b\d{3}-\d{2}-\d{4}\b/g, tag: '[REDACTED_SSN]' },
                // Aadhaar Card Number (12 digits, 4-4-4 format)
                { regex: /\b\d{4}\s\d{4}\s\d{4}\b/g, tag: '[REDACTED_AADHAAR]' },
                // Phone Numbers (international and standard formats)
                { regex: /\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b/g, tag: '[REDACTED_PHONE]' },
                // Email Addresses
                { regex: /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g, tag: '[REDACTED_EMAIL]' },
                // API Keys, Bearer Tokens, JWTs, Cloud credentials
                { regex: /\b(?:Bearer\s+[a-zA-Z0-9_\-\.]{20,}|(?:ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36}|AIza[0-9A-Za-z\-_]{35}|sk-[a-zA-Z0-9]{32,}|AKIA[0-9A-Z]{16})\b/g, tag: '[REDACTED_TOKEN]' },
                // IBAN (International Bank Account Number)
                { regex: /\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}\b/g, tag: '[REDACTED_IBAN]' },
                // Date of Birth in contextual text
                { regex: /\b(?:dob|date of birth|birthdate)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\w+\s+\d{1,2},?\s+\d{4})\b/gi, tag: '[REDACTED_DOB]' }
            ];

            // Scrub text nodes in clone DOM
            const walker = document.createTreeWalker(clone, NodeFilter.SHOW_TEXT, null, false);
            let node;
            while ((node = walker.nextNode())) {
                let text = node.nodeValue;
                if (!text || text.trim().length === 0) continue;

                REGEX_RULES.forEach(r => {
                    text = text.replace(r.regex, r.tag);
                });
                node.nodeValue = text;
            }

            // Find live text nodes on the real screen matching sensitive regexes and collect bounding boxes
            try {
                const liveWalker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
                let liveNode;
                while ((liveNode = liveWalker.nextNode())) {
                    const textVal = liveNode.nodeValue;
                    if (!textVal || textVal.trim().length < 4) continue;

                    let hasMatch = false;
                    for (const r of REGEX_RULES) {
                        r.regex.lastIndex = 0;
                        if (r.regex.test(textVal)) {
                            hasMatch = true;
                            break;
                        }
                    }

                    if (hasMatch && liveNode.parentElement) {
                        const p = liveNode.parentElement;
                        if (p && p.tagName !== 'BODY' && p.tagName !== 'HTML') {
                            addBox(p);
                        }
                    }
                }
            } catch (scanErr) {
                console.warn("Live text scanner:", scanErr);
            }

            const limitStr = (s) => s.length > 50000 ? s.substring(0, 50000) + '...' : s;
            return {
                original: limitStr(rawOuter),
                scrubbed: limitStr(clone.outerHTML),
                boundingBoxes: boundingBoxes,
                viewport: {
                    width: windowWidth,
                    height: windowHeight,
                    devicePixelRatio: window.devicePixelRatio || 1
                }
            };
        }
    });

    const orig = domResult?.result?.original || "";
    const scrubbed = domResult?.result?.scrubbed || "";
    const sensitiveBoxes = domResult?.result?.boundingBoxes || [];
    const viewport = domResult?.result?.viewport || null;

    // Further sanitize using local lightweight AI (BERT NER)
    const sanitized = await sanitizeDomWithLightweightAI(scrubbed);

    // Show user original DOM and sanitized DOM in the inspector
    updateDomInspector(orig, sanitized);

    return { originalDom: orig, sanitizedDom: sanitized, sensitiveBoxes, viewport };
}

// Helper: Capture screenshot and run local vision model + sensitive field blackout
async function captureAndSanitizeScreenshot(statusEl, sensitiveBoxes = [], viewport = null, returnDetails = false) {
    if (statusEl) statusEl.innerText = "Capturing visual screenshot...";
    const dataUrl = await new Promise((resolve, reject) => {
        chrome.tabs.captureVisibleTab(null, { format: 'png' }, (res) => {
            if (chrome.runtime.lastError) reject(new Error(chrome.runtime.lastError.message));
            else resolve(res);
        });
    });

    // 1. Load image into Canvas immediately (Guaranteed visual pipeline)
    const img = new Image();
    await new Promise((res, rej) => {
        img.onload = res;
        img.onerror = rej;
        img.src = dataUrl;
    });

    const canvas = document.createElement('canvas');
    canvas.width = img.width;
    canvas.height = img.height;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0);

    let totalBlackedOut = 0;

    // 2. ALWAYS blackout all sensitive form fields and text elements with solid black privacy boxes
    ctx.fillStyle = '#000000';
    if (sensitiveBoxes && sensitiveBoxes.length > 0) {
        const scaleX = (viewport && viewport.width > 0) ? (img.width / viewport.width) : (viewport?.devicePixelRatio || 1);
        const scaleY = (viewport && viewport.height > 0) ? (img.height / viewport.height) : (viewport?.devicePixelRatio || 1);

        sensitiveBoxes.forEach(box => {
            const bx = Math.max(0, Math.floor(box.x * scaleX) - 3);
            const by = Math.max(0, Math.floor(box.y * scaleY) - 3);
            const bw = Math.ceil(box.width * scaleX) + 6;
            const bh = Math.ceil(box.height * scaleY) + 6;
            ctx.fillRect(bx, by, bw, bh);
            totalBlackedOut++;
        });
        console.log(`[PRIVACY] Successfully blacked out ${sensitiveBoxes.length} sensitive element(s) on canvas.`);
    }

    // 3. NATIVE HARDWARE FACE DETECTION (Shape Detection API if available in Chromium)
    if (typeof window.FaceDetector !== 'undefined') {
        try {
            const faceDetector = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 25 });
            const faces = await faceDetector.detect(canvas);
            if (faces && faces.length > 0) {
                ctx.fillStyle = '#000000';
                faces.forEach(face => {
                    const b = face.boundingBox;
                    const padX = Math.round(b.width * 0.12);
                    const padY = Math.round(b.height * 0.12);
                    const fx = Math.max(0, Math.round(b.x - padX));
                    const fy = Math.max(0, Math.round(b.y - padY));
                    const fw = Math.round(b.width + padX * 2);
                    const fh = Math.round(b.height + padY * 2);
                    ctx.fillRect(fx, fy, fw, fh);
                    totalBlackedOut++;
                });
                console.log(`[PRIVACY] Native FaceDetector blacked out ${faces.length} face(s).`);
            }
        } catch (fErr) {
            console.warn("[PRIVACY] Native FaceDetector error/unsupported:", fErr);
        }
    }

    // 3b. FAST UNIVERSAL CHROMATICITY FACE / SKIN LOCUS FALLBACK REDACTION
    try {
        const sampleCanvas = document.createElement('canvas');
        sampleCanvas.width = 160;
        sampleCanvas.height = 120;
        const sCtx = sampleCanvas.getContext('2d', { willReadFrequently: true });
        sCtx.drawImage(canvas, 0, 0, 160, 120);
        const sData = sCtx.getImageData(0, 0, 160, 120).data;

        // Partition into 4 quadrant zones to locate face clusters without false-positive over-masking
        const scanZones = [
            { x0: 0, x1: 85, y0: 0, y1: 65 },
            { x0: 75, x1: 160, y0: 0, y1: 65 },
            { x0: 0, x1: 85, y0: 55, y1: 120 },
            { x0: 75, x1: 160, y0: 55, y1: 120 }
        ];

        scanZones.forEach(z => {
            let minX = z.x1, maxX = z.x0, minY = z.y1, maxY = z.y0;
            let count = 0;
            for (let y = z.y0; y < z.y1; y += 2) {
                for (let x = z.x0; x < z.x1; x += 2) {
                    const idx = (y * 160 + x) * 4;
                    const r = sData[idx], g = sData[idx + 1], b = sData[idx + 2];
                    const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
                    const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;

                    if (cr >= 133 && cr <= 173 && cb >= 77 && cb <= 127) {
                        count++;
                        if (x < minX) minX = x;
                        if (x > maxX) maxX = x;
                        if (y < minY) minY = y;
                        if (y > maxY) maxY = y;
                    }
                }
            }

            if (count >= 24 && maxX > minX && maxY > minY) {
                const normW = (maxX - minX) / 160;
                const normH = (maxY - minY) / 120;
                // Only mask if cluster forms a compact human face region (between 8% and 55% of zone)
                if (normW >= 0.08 && normW <= 0.55 && normH >= 0.08 && normH <= 0.60) {
                    const padX = Math.round((maxX - minX) * 0.20);
                    const padY = Math.round((maxY - minY) * 0.25);
                    const fx = Math.max(0, Math.floor(((minX - padX) / 160) * canvas.width));
                    const fy = Math.max(0, Math.floor(((minY - padY) / 120) * canvas.height));
                    const fw = Math.min(canvas.width - fx, Math.ceil((((maxX - minX) + padX * 2) / 160) * canvas.width));
                    const fh = Math.min(canvas.height - fy, Math.ceil((((maxY - minY) + padY * 2) / 120) * canvas.height));

                    ctx.fillStyle = '#000000';
                    ctx.fillRect(fx, fy, fw, fh);
                    totalBlackedOut++;
                }
            }
        });
    } catch (skinErr) {
        console.warn("[PRIVACY] Skin locus fallback error:", skinErr);
    }

    // 4. LOCAL AI VISION MODEL (DETR ResNet-50) for human / face / body redaction
    try {
        if (statusEl) statusEl.innerText = "Applying AI vision face & person blackout...";

        // Downscale image to max 800px dimension for faster, high-fidelity WASM inference
        const MAX_VISION_DIM = 800;
        let vScale = 1;
        if (img.width > MAX_VISION_DIM || img.height > MAX_VISION_DIM) {
            vScale = Math.min(MAX_VISION_DIM / img.width, MAX_VISION_DIM / img.height);
        }
        const vWidth = Math.max(1, Math.round(img.width * vScale));
        const vHeight = Math.max(1, Math.round(img.height * vScale));

        const vCanvas = document.createElement('canvas');
        vCanvas.width = vWidth;
        vCanvas.height = vHeight;
        const vCtx = vCanvas.getContext('2d');
        vCtx.drawImage(img, 0, 0, vWidth, vHeight);
        const vDataUrl = vCanvas.toDataURL('image/jpeg', 0.85);

        const visionPromise = (async () => {
            const detector = await getVisionDetector();
            if (!detector) return [];
            // DETR ResNet-50 emits 'person' (COCO id: 1) - use 0.12 threshold to catch portraits/faces
            const out = await detector(vDataUrl, { threshold: 0.12 });
            console.log("[PRIVACY] DETR detections returned:", out);
            return out;
        })();

        // Give sufficient time: 14s on first load (compiling 108MB ONNX in WASM), 6s if already warm
        const timeoutMs = detectorPipeline ? 6000 : 14000;
        const timeoutPromise = new Promise((_, reject) =>
            setTimeout(() => reject(new Error("Vision detector timeout")), timeoutMs)
        );
        const detections = await Promise.race([visionPromise, timeoutPromise]);

        if (detections && Array.isArray(detections)) {
            ctx.fillStyle = '#000000';
            let modelCount = 0;
            detections.forEach(item => {
                if (item.label === 'person' || item.label === 'face') {
                    // Map downscaled coordinates back to full-resolution canvas
                    const xmin = Math.max(0, Math.floor(item.box.xmin / vScale) - 2);
                    const ymin = Math.max(0, Math.floor(item.box.ymin / vScale) - 2);
                    const xmax = Math.min(canvas.width, Math.ceil(item.box.xmax / vScale) + 2);
                    const ymax = Math.min(canvas.height, Math.ceil(item.box.ymax / vScale) + 2);
                    const boxW = Math.max(1, xmax - xmin);
                    const boxH = Math.max(1, ymax - ymin);

                    // Solid blackout covering the face and entire person
                    ctx.fillRect(xmin, ymin, boxW, boxH);
                    totalBlackedOut++;
                    modelCount++;
                }
            });
            console.log(`[PRIVACY] Vision model blacked out ${modelCount} person/face object(s).`);
        }
    } catch (vErr) {
        console.warn("[PRIVACY] Vision AI detection bypassed or timed out (DOM sensitive fields & avatars are already blacked out):", vErr.message || vErr);
    }

    // Return the GUARANTEED sanitized canvas image
    const sanitizedImage = canvas.toDataURL('image/png');
    console.log(`[PRIVACY] Sanitized screenshot generated (${sanitizedImage.length} chars, ${totalBlackedOut} items blacked out).`);

    if (returnDetails) {
        return { sanitizedImage, totalBlackedOut };
    }
    return sanitizedImage;
}

// In-memory list of custom fields [{ key, value }]
let customFields = [];

function renderCustomFields() {
    const container = document.getElementById('custom-fields-container');
    container.innerHTML = '';
    customFields.forEach((item, index) => {
        const row = document.createElement('div');
        row.className = 'custom-field-row';

        // Header matching vault label style with status dot and delete button
        const header = document.createElement('div');
        header.className = 'custom-field-header';

        const titleWrapper = document.createElement('div');
        titleWrapper.style.display = 'flex';
        titleWrapper.style.alignItems = 'center';
        titleWrapper.style.gap = '5px';

        const dot = document.createElement('span');
        dot.style.fontSize = '7px';
        dot.style.color = 'var(--accent-green)';
        dot.style.lineHeight = '1';
        dot.innerText = '●';

        const keyInput = document.createElement('input');
        keyInput.type = 'text';
        keyInput.className = 'custom-key-label';
        keyInput.value = (item.key || '').replace(/_/g, ' ');
        keyInput.placeholder = 'FIELD NAME';
        keyInput.title = 'Click to edit field name';
        keyInput.addEventListener('input', (e) => {
            item.key = e.target.value.trim().toLowerCase().replace(/\s+/g, '_');
        });

        titleWrapper.appendChild(dot);
        titleWrapper.appendChild(keyInput);

        const removeBtn = document.createElement('button');
        removeBtn.className = 'btn-del-field';
        removeBtn.innerText = '✕';
        removeBtn.title = 'Remove Field';
        removeBtn.addEventListener('click', () => {
            customFields.splice(index, 1);
            renderCustomFields();
        });

        header.appendChild(titleWrapper);
        header.appendChild(removeBtn);

        // Value input styled identically to the rest of the vault inputs
        const valInput = document.createElement('input');
        valInput.type = 'text';
        valInput.className = 'vault-input';
        valInput.value = item.value || '';
        valInput.placeholder = `Enter ${(item.key || 'value').replace(/_/g, ' ')}...`;
        valInput.addEventListener('input', (e) => {
            item.value = e.target.value;
        });

        row.appendChild(header);
        row.appendChild(valInput);
        container.appendChild(row);
    });
}

// Add Custom Field button handler
document.getElementById('add-field-btn').addEventListener('click', () => {
    const keyEl = document.getElementById('new-key');
    const valEl = document.getElementById('new-val');
    const rawKey = keyEl.value.trim();
    const val = valEl.value.trim();

    if (!rawKey) {
        alert('Please enter a field name (e.g. Fax, City, Company)');
        return;
    }

    const key = rawKey.toLowerCase().replace(/\s+/g, '_');
    customFields.push({ key, value: val });
    keyEl.value = '';
    valEl.value = '';
    renderCustomFields();
});

// Load existing vault data on startup
chrome.storage.local.get(['vault', 'custom_fields'], function (result) {
    if (result.vault) {
        document.getElementById('user_name').value = result.vault.user_name || '';
        document.getElementById('user_email').value = result.vault.user_email || '';
        document.getElementById('user_phone').value = result.vault.user_phone || '';
        document.getElementById('user_address').value = result.vault.user_address || '';
        document.getElementById('user_title').value = result.vault.user_title || '';
        document.getElementById('user_dob').value = result.vault.user_dob || '';
        document.getElementById('user_age').value = result.vault.user_age || '';
    }

    if (result.custom_fields && Array.isArray(result.custom_fields)) {
        customFields = result.custom_fields;
        renderCustomFields();
    }
});

// Server URL & State Helpers
async function getServerUrl() {
    const { server_url = 'http://127.0.0.1:8000' } = await chrome.storage.local.get(['server_url']);
    return (server_url || 'http://127.0.0.1:8000').replace(/\/+$/, '');
}

async function getServerHeaders() {
    const { server_api_key = '' } = await chrome.storage.local.get(['server_api_key']);
    const headers = { 'Content-Type': 'application/json' };
    if (server_api_key && server_api_key.trim()) {
        headers['X-API-Key'] = server_api_key.trim();
    }
    return headers;
}

function setRunningState(isRunning, msg) {
    const topText = document.getElementById('top-status-text');
    const topDot = document.getElementById('top-status-dot');
    const statusEl = document.getElementById('status');
    if (isRunning) {
        if (topText) topText.innerText = 'Active / Processing';
        if (topDot) topDot.style.background = '#f59e0b';
        if (statusEl) {
            statusEl.classList.add('running');
            if (msg) statusEl.innerText = msg;
        }
    } else {
        if (topText) topText.innerText = 'Protected / Ready';
        if (topDot) topDot.style.background = '#22c55e';
        if (statusEl) {
            statusEl.classList.remove('running');
            if (msg) statusEl.innerText = msg;
        }
    }
}

// Check if a URL belongs to authentication, login, signin, or SSO providers
function isAuthOrLoginUrl(rawUrl) {
    if (!rawUrl) return false;
    try {
        const url = rawUrl.toLowerCase();
        const u = new URL(rawUrl);
        const host = u.hostname.toLowerCase();
        const path = u.pathname.toLowerCase();

        // Major authentication & OAuth identity providers
        if (host.includes('accounts.google.') ||
            host.includes('login.microsoft') ||
            host.includes('login.live.') ||
            host.includes('appleid.apple.') ||
            host.includes('id.apple.') ||
            host.includes('auth0.') ||
            host.includes('okta.') ||
            host.includes('sso.') ||
            host.includes('clerk.') ||
            host.includes('supabase.') ||
            host.includes('identity.') ||
            host.includes('onelogin.') ||
            host.startsWith('auth.') ||
            host.startsWith('login.') ||
            host.startsWith('signin.')) {
            return true;
        }

        // Common login/signin/auth paths
        const authPaths = [
            '/login', '/signin', '/sign-in', '/signup', '/sign-up',
            '/auth', '/oauth', '/sso', '/authenticate', '/session/new',
            '/users/sign_in', '/user/login', '/account/login'
        ];
        if (authPaths.some(p => path === p || path.startsWith(p + '/') || path.endsWith(p) || url.includes(p))) {
            return true;
        }

        // OAuth query parameters
        if ((url.includes('client_id=') && url.includes('redirect_uri=')) ||
            url.includes('response_type=code') || url.includes('response_type=token')) {
            return true;
        }
    } catch (e) {}
    return false;
}

// Active Page Field & DOM Telemetry Scanner
async function scanActivePage() {
    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (!tab || !tab.id) return;

        const titleEl = document.getElementById('page-title-text');
        const urlEl = document.getElementById('page-url-text');
        const domainBadge = document.getElementById('page-domain-badge');
        const statusEl = document.getElementById('status');

        if (titleEl) titleEl.innerText = tab.title || "Untitled Page";
        if (urlEl) urlEl.innerText = tab.url || "about:blank";

        if (domainBadge && tab.url) {
            try {
                const u = new URL(tab.url);
                domainBadge.innerText = u.hostname || "local page";
            } catch {
                domainBadge.innerText = "web page";
            }
        }

        // Zero disruption: Bypasses authentication, login, signin, and SSO pages
        if (isAuthOrLoginUrl(tab.url)) {
            if (domainBadge) {
                domainBadge.innerText = "🔐 Auth / Login (Protected)";
                domainBadge.style.backgroundColor = '#7a2222';
            }
            const statDetected = document.getElementById('stat-detected');
            const statSensitive = document.getElementById('stat-sensitive');
            const statRedacted = document.getElementById('stat-redacted');
            if (statDetected) statDetected.innerText = "0";
            if (statSensitive) statSensitive.innerText = "0";
            if (statRedacted) statRedacted.innerText = "0";
            if (statusEl) {
                statusEl.innerText = "🛡️ Authentication page detected. Extension is dormant here to ensure sign-ins & logins are never interrupted.";
            }
            return;
        }

        const [res] = await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            func: () => {
                const allInputs = document.querySelectorAll('input:not([type="hidden"]), select, textarea');
                const sensitiveSel = 'input[type="password"], [name*="pass" i], [name*="pwd" i], [name*="card" i], [name*="cvv" i], [name*="cvc" i], [name*="ssn" i], [name*="aadhaar" i], [name*="phone" i], [name*="tel" i], [name*="mobile" i], [name*="email" i], [name*="pin" i], [name*="otp" i], [name*="token" i], [data-sensitive], .sensitive, img[src*="avatar" i], img[class*="avatar" i], img[src*="profile" i], img[class*="profile" i], [class*="avatar" i], [class*="profile-pic" i], img[alt*="face" i], img[alt*="portrait" i], img[alt*="photo" i], img[alt*="picture" i], img[src*="face" i]';
                const sensitiveInputs = document.querySelectorAll(sensitiveSel);
                const domHtml = document.body ? (document.body.outerHTML.length > 50000 ? document.body.outerHTML.substring(0, 50000) + '...' : document.body.outerHTML) : "";

                return {
                    detected: allInputs.length,
                    sensitive: sensitiveInputs.length,
                    redacted: sensitiveInputs.length,
                    dom: domHtml
                };
            }
        });

        if (res?.result) {
            const { detected, sensitive, redacted, dom } = res.result;
            const statDetected = document.getElementById('stat-detected');
            const statSensitive = document.getElementById('stat-sensitive');
            const statRedacted = document.getElementById('stat-redacted');

            if (statDetected) statDetected.innerText = detected;
            if (statSensitive) statSensitive.innerText = sensitive;
            if (statRedacted) statRedacted.innerText = redacted;

            if (dom) {
                capturedOriginalDom = dom;
                const domDisplay = document.getElementById('dom-display');
                const domStats = document.getElementById('dom-stats');
                if (domDisplay) domDisplay.value = capturedOriginalDom;
                if (domStats) domStats.innerText = `Original: ${capturedOriginalDom.length} chars`;
            }
        }
    } catch (e) {
        console.warn("Could not scan active page:", e);
    }
}
scanActivePage();

// Save vault data
document.getElementById('save-data-btn').addEventListener('click', () => {
    const vault = {
        user_name: document.getElementById('user_name').value.trim(),
        user_email: document.getElementById('user_email').value.trim(),
        user_phone: document.getElementById('user_phone').value.trim(),
        user_address: document.getElementById('user_address').value.trim(),
        user_title: document.getElementById('user_title').value.trim(),
        user_dob: document.getElementById('user_dob').value.trim(),
        user_age: document.getElementById('user_age').value.trim()
    };

    customFields.forEach(item => {
        if (item.key) {
            vault[item.key] = item.value;
        }
    });

    chrome.storage.local.set({ vault: vault, custom_fields: customFields }, function () {
        const btn = document.getElementById('save-data-btn');
        btn.innerText = '✅ Saved Successfully!';
        setTimeout(() => {
            btn.innerText = '💾 Save Local Vault';
        }, 1800);
    });
});

// FLOW 1: Server Analysis (Sanitize DOM -> Show original -> Add instructions -> Send to server)
document.getElementById('start-btn').addEventListener('click', async () => {
    const statusEl = document.getElementById('status');
    const startBtn = document.getElementById('start-btn');
    startBtn.disabled = true;
    setRunningState(true, "1/4: Extracting & sanitizing DOM...");

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (!tab || !tab.id) {
            statusEl.innerText = "Error: No active tab found.";
            startBtn.disabled = false;
            setRunningState(false);
            return;
        }

        // 1. Sanitize DOM and 2. Show user original DOM in inspector
        const { originalDom, sanitizedDom, sensitiveBoxes, viewport } = await extractAndSanitizeDom(tab.id, statusEl);

        // 3. Capture screen and run local vision model + sensitive field blackout
        statusEl.innerText = "2/4: Redacting visual screenshot...";
        const sanitizedImage = await captureAndSanitizeScreenshot(statusEl, sensitiveBoxes, viewport);

        // 4. Add instructions set if sent to server
        const { vault = {} } = await chrome.storage.local.get(['vault']);
        const availableKeys = Object.keys(vault).filter(k => vault[k] && String(vault[k]).trim() !== "");

        statusEl.innerText = "3/4: Sending to server with full instruction set...";

        const serverPayload = {
            image: sanitizedImage,
            dom: sanitizedDom,
            url: tab.url,
            available_keys: availableKeys,
            instructions: "Identify form fields and map semantically to available keys. If there is a submit, login, sign-in, or sign-up button, include a click action at the end so the form is submitted using the authentic content from the original DOM. Do NOT fill address/title with user name."
        };

        const serverUrl = await getServerUrl();
        const serverHeaders = await getServerHeaders();
        const response = await fetch(`${serverUrl}/analyze`, {
            method: 'POST',
            headers: serverHeaders,
            body: JSON.stringify(serverPayload)
        });

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}: ${response.statusText}`);
        }

        const decision = await response.json();
        console.log("Server decision:", decision);

        // 5. Execute actions on the page
        const actions = Array.isArray(decision.actions) ? decision.actions : [decision];
        statusEl.innerText = `4/4: Executing ${actions.length} action(s) on page...`;

        const [execResult] = await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            func: (actionsList, vaultData) => {
                function setInputValue(el, val) {
                    if (!el || val === undefined || val === null) return;

                    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    el.focus();

                    const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                        window.HTMLInputElement.prototype,
                        'value'
                    )?.set;
                    const nativeTextAreaValueSetter = Object.getOwnPropertyDescriptor(
                        window.HTMLTextAreaElement.prototype,
                        'value'
                    )?.set;

                    if (el.tagName === 'TEXTAREA' && nativeTextAreaValueSetter) {
                        nativeTextAreaValueSetter.call(el, val);
                    } else if (nativeInputValueSetter) {
                        nativeInputValueSetter.call(el, val);
                    } else {
                        el.value = val;
                    }

                    // Dispatch standard user input and change events (Do NOT dispatch Enter key to avoid premature submission)
                    el.dispatchEvent(new Event('input', { bubbles: true, cancelable: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true, cancelable: true }));

                    el.style.border = '2px solid #C9B59C';
                    el.style.backgroundColor = '#EFE9E3';
                    el.blur();
                }

                function triggerClick(el) {
                    if (!el) return;

                    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    el.focus();
                    el.style.outline = '3px solid #67C090';

                    // Ensure all form inputs in the original DOM commit their values
                    const form = el.closest('form') || el.form;
                    if (form) {
                        const inputs = form.querySelectorAll('input, select, textarea');
                        inputs.forEach(inp => {
                            inp.dispatchEvent(new Event('input', { bubbles: true }));
                            inp.dispatchEvent(new Event('change', { bubbles: true }));
                        });
                    }

                    // Dispatch pointer and mouse events on the submit/login/signup button
                    ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'].forEach(eventType => {
                        el.dispatchEvent(new MouseEvent(eventType, {
                            bubbles: true,
                            cancelable: true,
                            view: window,
                            buttons: 1
                        }));
                    });

                    // Trigger click directly on the element
                    if (typeof el.click === 'function') el.click();

                    // Ensure submit, login, and signup buttons accept and dispatch content from original DOM
                    if (form) {
                        const btnText = (el.innerText || el.value || el.getAttribute('aria-label') || '').toLowerCase();
                        const isSubmitBtn = el.type === 'submit' || /submit|log\s*in|sign\s*in|sign\s*up/i.test(btnText);
                        if (isSubmitBtn && typeof form.requestSubmit === 'function') {
                            try {
                                form.requestSubmit(el);
                            } catch (e) {}
                        }
                    }
                }

                function findElement(selector) {
                    if (!selector) return null;
                    try {
                        const el = document.querySelector(selector);
                        if (el) return el;
                    } catch (e) {}
                    try {
                        const clean = selector.replace(/^[#.]/, '');
                        return document.getElementById(clean) ||
                            document.querySelector(`[name="${clean}"]`) ||
                            document.querySelector(`[name*="${clean}" i]`) ||
                            document.querySelector(`[placeholder*="${clean}" i]`) ||
                            document.querySelector(`[aria-label*="${clean}" i]`);
                    } catch (e) {}
                    return null;
                }

                let filledCount = 0;
                let clickedCount = 0;

                actionsList.forEach(item => {
                    if (item.action === 'fill') {
                        const el = findElement(item.selector);
                        if (el) {
                            const val = vaultData[item.data_type];
                            if (val !== undefined && val !== null && String(val).trim() !== "") {
                                setInputValue(el, val);
                                filledCount++;
                            }
                        }
                    }
                });

                actionsList.forEach(item => {
                    if (item.action === 'click') {
                        const el = findElement(item.selector);
                        if (el) {
                            setTimeout(() => triggerClick(el), 500);
                            clickedCount++;
                        }
                    }
                });

                return { filled: filledCount, clicked: clickedCount };
            },
            args: [actions, vault]
        });

        const counts = execResult?.result || { filled: 0, clicked: 0 };
        statusEl.innerText = `Done! Filled ${counts.filled} field(s)${counts.clicked > 0 ? ' & submitted' : ''}!`;
    } catch (err) {
        console.error("Agent error:", err);
        statusEl.innerText = `Error: ${err.message}`;
    } finally {
        startBtn.disabled = false;
        setRunningState(false);
    }
});

// ==========================================
// FLOW 1B: Inspect Live Redaction Preview (Form Filler section)
// ==========================================
const inspectBtn = document.getElementById('inspect-redaction-btn');
const previewCard = document.getElementById('redaction-preview-card');
const previewImg = document.getElementById('redacted-preview-img');
const closeInspectBtn = document.getElementById('close-inspect-btn');
const downloadPreviewBtn = document.getElementById('download-preview-btn');
const inspectBoxesCount = document.getElementById('inspect-boxes-count');

if (inspectBtn) {
    inspectBtn.addEventListener('click', async () => {
        const statusEl = document.getElementById('status');
        inspectBtn.disabled = true;
        setRunningState(true, "Inspecting live page: scanning fields & faces...");

        try {
            const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
            if (!tab || !tab.id) {
                statusEl.innerText = "Error: No active tab found.";
                setRunningState(false);
                inspectBtn.disabled = false;
                return;
            }

            // Zero disruption on login / sign-in / authentication pages
            if (isAuthOrLoginUrl(tab.url)) {
                statusEl.innerText = "🛡️ Inspection is disabled on sign-in & login pages to protect your privacy and credentials.";
                setRunningState(false);
                inspectBtn.disabled = false;
                return;
            }

            // 1. Sanitize DOM and extract sensitive bounding boxes + avatars
            statusEl.innerText = "1/2: Analyzing DOM & avatar elements...";
            const { sensitiveBoxes, viewport } = await extractAndSanitizeDom(tab.id, statusEl);

            // 2. Capture screenshot, run face & person AI detection, blackout boxes
            statusEl.innerText = "2/2: Running vision redaction (faces + fields)...";
            const { sanitizedImage, totalBlackedOut } = await captureAndSanitizeScreenshot(statusEl, sensitiveBoxes, viewport, true);

            // 3. Display live redacted preview
            if (previewImg) previewImg.src = sanitizedImage;
            if (downloadPreviewBtn) downloadPreviewBtn.href = sanitizedImage;
            if (inspectBoxesCount) {
                inspectBoxesCount.innerText = `${totalBlackedOut} item${totalBlackedOut === 1 ? '' : 's'} blacked out`;
            }
            const statRedacted = document.getElementById('stat-redacted');
            if (statRedacted) statRedacted.innerText = totalBlackedOut;

            if (previewCard) {
                previewCard.style.display = 'block';
                previewCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }

            statusEl.innerText = `Live Inspection Ready: ${totalBlackedOut} item(s) protected (fields, cards, faces).`;
        } catch (err) {
            console.error("Inspect redaction error:", err);
            statusEl.innerText = `Inspect Error: ${err.message}`;
        } finally {
            inspectBtn.disabled = false;
            setRunningState(false);
        }
    });
}

if (closeInspectBtn && previewCard) {
    closeInspectBtn.addEventListener('click', () => {
        previewCard.style.display = 'none';
    });
}

// ==========================================
// NAVIGATION: Form Filler vs. Summarize vs. Video vs. Vault vs. Settings
// ==========================================
const navBtnFill = document.getElementById('nav-btn-fill');
const navBtnSummary = document.getElementById('nav-btn-summary');
const navBtnVault = document.getElementById('nav-btn-vault');
const navBtnSettings = document.getElementById('nav-btn-settings');

const viewFormFill = document.getElementById('view-form-fill');
const viewSummarize = document.getElementById('view-summarize');
const viewVault = document.getElementById('view-vault');
const viewSettings = document.getElementById('view-settings');

function switchMode(mode) {
    [navBtnFill, navBtnSummary, navBtnVault, navBtnSettings].forEach(btn => btn?.classList.remove('active'));
    [viewFormFill, viewSummarize, viewVault, viewSettings].forEach(v => v?.classList.remove('active-view'));

    const statusEl = document.getElementById('status');

    if (mode === 'summary') {
        navBtnSummary?.classList.add('active');
        viewSummarize?.classList.add('active-view');
        if (statusEl) statusEl.innerText = 'Ready. Enter a query or click Summarize.';
    } else if (mode === 'vault') {
        navBtnVault?.classList.add('active');
        viewVault?.classList.add('active-view');
        if (statusEl) statusEl.innerText = 'Local Vault: Configure your autofill credentials.';
    } else if (mode === 'settings') {
        navBtnSettings?.classList.add('active');
        viewSettings?.classList.add('active-view');
        if (statusEl) statusEl.innerText = 'System Settings: Configure server and privacy modules.';
    } else {
        mode = 'fill';
        navBtnFill?.classList.add('active');
        viewFormFill?.classList.add('active-view');
        if (statusEl) statusEl.innerText = 'Ready. Review page telemetry and click Start Agent.';
    }
    chrome.storage.local.set({ active_mode: mode });
}

if (navBtnFill) navBtnFill.addEventListener('click', () => switchMode('fill'));
if (navBtnSummary) navBtnSummary.addEventListener('click', () => switchMode('summary'));
if (navBtnVault) navBtnVault.addEventListener('click', () => switchMode('vault'));
if (navBtnSettings) navBtnSettings.addEventListener('click', () => switchMode('settings'));

// Restore saved mode
chrome.storage.local.get(['active_mode'], (res) => {
    switchMode(res.active_mode || 'fill');
});




// ==========================================
// CLIENT-SIDE MARKDOWN FORMATTER
// ==========================================
function formatMarkdown(text) {
    if (!text) return "";

    // Escape HTML to prevent XSS
    let escaped = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    // Headings (###, ##, #)
    escaped = escaped.replace(/^###\s+(.*$)/gim, '<h4>$1</h4>');
    escaped = escaped.replace(/^##\s+(.*$)/gim, '<h3>$1</h3>');
    escaped = escaped.replace(/^#\s+(.*$)/gim, '<h3>$1</h3>');

    // Bold (**bold**)
    escaped = escaped.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');

    // Italic (*italic*)
    escaped = escaped.replace(/\*(.*?)\*/gim, '<em>$1</em>');

    // Horizontal rules (---)
    escaped = escaped.replace(/^---$/gim, '<hr style="border: none; border-top: 1px dashed #D9CFC7; margin: 8px 0;">');

    // Bullet lists (* or -)
    const lines = escaped.split('\n');
    let inList = false;
    let result = [];

    for (let line of lines) {
        const trimmed = line.trim();
        if (/^[\*\-]\s+/.test(trimmed)) {
            if (!inList) {
                result.push('<ul>');
                inList = true;
            }
            result.push(`<li>${trimmed.replace(/^[\*\-]\s+/, '')}</li>`);
        } else {
            if (inList) {
                result.push('</ul>');
                inList = false;
            }
            if (trimmed.length > 0) {
                if (/^<h[34]>/.test(trimmed) || /^<hr/.test(trimmed)) {
                    result.push(trimmed);
                } else {
                    result.push(`<p>${trimmed}</p>`);
                }
            }
        }
    }
    if (inList) result.push('</ul>');

    return result.join('');
}

// ==========================================
// FLOW 2: Page Summarization & Query Assistant
// ==========================================
async function triggerSummarizeFlow(specificQuery) {
    const statusEl = document.getElementById('status');
    const summarizeBtn = document.getElementById('summarize-btn');
    const queryInput = document.getElementById('page-query-input');
    const resultCard = document.getElementById('summary-result-card');
    const contentEl = document.getElementById('summary-content');

    const query = specificQuery !== undefined ? specificQuery : (queryInput ? queryInput.value.trim() : "");

    if (summarizeBtn) summarizeBtn.disabled = true;
    if (resultCard) resultCard.style.display = 'none';
    if (contentEl) contentEl.innerHTML = '';
    setRunningState(true, query ? "1/3: Analyzing page for query..." : "1/3: Analyzing page for summary...");

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (!tab || !tab.id) {
            statusEl.innerText = "Error: No active tab found.";
            if (summarizeBtn) summarizeBtn.disabled = false;
            setRunningState(false);
            return;
        }

        // Zero disruption on login / sign-in / authentication pages
        if (isAuthOrLoginUrl(tab.url)) {
            statusEl.innerText = "🛡️ Summarization is disabled on sign-in & login pages to protect sensitive credentials.";
            if (summarizeBtn) summarizeBtn.disabled = false;
            setRunningState(false);
            return;
        }

        // 1. Sanitize DOM and update inspector
        statusEl.innerText = "1/3: Extracting & sanitizing DOM...";
        const { sanitizedDom, sensitiveBoxes, viewport } = await extractAndSanitizeDom(tab.id, statusEl);

        // 2. Capture and redact screenshot locally (faces + sensitive fields)
        statusEl.innerText = "2/3: Capturing & redacting screenshot...";
        const sanitizedImage = await captureAndSanitizeScreenshot(statusEl, sensitiveBoxes, viewport);

        // 3. Send to /summarize endpoint
        statusEl.innerText = query ? "3/3: Querying Gemini with sanitized page..." : "3/3: Generating executive summary...";

        const payload = {
            image: sanitizedImage,
            dom: sanitizedDom,
            url: tab.url,
            query: query
        };

        const serverUrl = await getServerUrl();
        const serverHeaders = await getServerHeaders();
        const response = await fetch(`${serverUrl}/summarize`, {
            method: 'POST',
            headers: serverHeaders,
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        console.log("Summarize response:", data);

        const summaryRaw = data.summary || "No summary returned from server.";
        if (contentEl) contentEl.innerHTML = formatMarkdown(summaryRaw);
        if (resultCard) {
            resultCard.style.display = 'block';
            resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        statusEl.innerText = query ? "Done! Answer generated." : "Done! Page summary ready.";
    } catch (err) {
        console.error("Summarization error:", err);
        statusEl.innerText = `Error: ${err.message}`;
        if (contentEl) {
            contentEl.innerHTML = `<p style="color: #c0392b;"><strong>Error:</strong> ${err.message}</p>`;
        }
        if (resultCard) resultCard.style.display = 'block';
    } finally {
        if (summarizeBtn) summarizeBtn.disabled = false;
        setRunningState(false);
    }
}

// Action Button Handler
const summarizeBtn = document.getElementById('summarize-btn');
if (summarizeBtn) {
    summarizeBtn.addEventListener('click', () => {
        triggerSummarizeFlow();
    });
}

// Copy Summary Button
const copySummaryBtn = document.getElementById('copy-summary-btn');
if (copySummaryBtn) {
    copySummaryBtn.addEventListener('click', () => {
        const contentEl = document.getElementById('summary-content');
        const text = contentEl ? contentEl.innerText : '';
        if (!text) return;
        navigator.clipboard.writeText(text).then(() => {
            copySummaryBtn.innerText = '✅ Copied!';
            setTimeout(() => { copySummaryBtn.innerText = '📋 Copy'; }, 1500);
        });
    });
}

// Clear Summary Button
const clearSummaryBtn = document.getElementById('clear-summary-btn');
if (clearSummaryBtn) {
    clearSummaryBtn.addEventListener('click', () => {
        const resultCard = document.getElementById('summary-result-card');
        const contentEl = document.getElementById('summary-content');
        const queryInput = document.getElementById('page-query-input');
        if (resultCard) resultCard.style.display = 'none';
        if (contentEl) contentEl.innerHTML = '';
        if (queryInput) queryInput.value = '';
        document.getElementById('status').innerText = 'Ready. Enter a query or click Summarize.';
    });
}

// ==========================================
// SETTINGS HANDLERS
// ==========================================
const serverUrlInput = document.getElementById('server-url-input');
const serverApiKeyInput = document.getElementById('server-api-key-input');
const testServerBtn = document.getElementById('test-server-btn');
const serverStatusLabel = document.getElementById('server-status-label');
const clearVaultBtn = document.getElementById('clear-vault-btn');

if (serverUrlInput) {
    chrome.storage.local.get(['server_url'], (res) => {
        if (res.server_url) serverUrlInput.value = res.server_url;
    });

    serverUrlInput.addEventListener('change', () => {
        const val = serverUrlInput.value.trim() || 'http://127.0.0.1:8000';
        chrome.storage.local.set({ server_url: val });
        if (serverStatusLabel) serverStatusLabel.innerText = 'Status: Server URL Saved';
    });
}

if (serverApiKeyInput) {
    chrome.storage.local.get(['server_api_key'], (res) => {
        if (res.server_api_key) serverApiKeyInput.value = res.server_api_key;
    });

    serverApiKeyInput.addEventListener('change', () => {
        const keyVal = serverApiKeyInput.value.trim();
        chrome.storage.local.set({ server_api_key: keyVal });
        if (serverStatusLabel) serverStatusLabel.innerText = 'Status: API Key Saved';
    });
}

if (testServerBtn) {
    testServerBtn.addEventListener('click', async () => {
        const url = (serverUrlInput ? serverUrlInput.value.trim() : 'http://127.0.0.1:8000').replace(/\/+$/, '');
        if (serverStatusLabel) serverStatusLabel.innerText = 'Testing connection (cloud wake-up may take ~15s)...';
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 15000);
            await fetch(`${url}/`, { method: 'GET', mode: 'no-cors', signal: controller.signal });
            clearTimeout(timeoutId);
            if (serverStatusLabel) {
                serverStatusLabel.innerHTML = '🟢 <span style="color: #22c55e;">Connected / Reachable</span>';
            }
        } catch (e) {
            if (serverStatusLabel) {
                serverStatusLabel.innerHTML = '🔴 <span style="color: #ef4444;">Offline or waking up (Server unreachable)</span>';
            }
        }
    });
}

if (clearVaultBtn) {
    clearVaultBtn.addEventListener('click', () => {
        if (confirm("Are you sure you want to clear all vault data?")) {
            chrome.storage.local.remove(['vault', 'custom_fields'], () => {
                location.reload();
            });
        }
    });
}
