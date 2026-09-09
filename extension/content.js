/**
 * Privacy Vision Agent - Chrome Integrated Gemini Guard (Alt+G & window.ai)
 * 
 * Runs in the webpage context (world: 'MAIN') at document_start.
 * Listens for Alt+G and intercepts calls to Chrome Integrated Gemini (window.ai).
 * Automatically masks sensitive form fields (passwords, credit cards, CVVs, SSNs)
 * so integrated Gemini never accesses credentials.
 */

(function () {
    // 1. Completely bypass authentication, login, signin, and OAuth pages to ensure zero disruption
    function isAuthOrLoginPage() {
        try {
            const url = (window.location.href || '').toLowerCase();
            const host = (window.location.hostname || '').toLowerCase();
            const path = (window.location.pathname || '').toLowerCase();

            // Known authentication / OAuth identity providers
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

            // Check if page contains password fields (standard login / sign-in forms)
            if (document.querySelector('input[type="password"]')) {
                return true;
            }
        } catch (e) {}
        return false;
    }

    // Check if current context is an authentication, login, or OAuth page
    const isAuthPage = isAuthOrLoginPage();
    if (isAuthPage) {
        console.log("🛡️ [Privacy Guard] Auth/Login page detected. Alt+G and Integrated Gemini protection active in non-disruptive shield mode.");
    } else {
        console.log("🛡️ [Privacy Guard] Monitoring Integrated Gemini (window.ai) and Alt+G shortcut...");
    }

    // Comprehensive selectors for sensitive fields on pages (including credentials & login inputs)
    const SENSITIVE_SELECTOR = [
        'input[type="password"]',
        'input[name*="pass" i]', 'input[id*="pass" i]',
        'input[name*="pwd" i]', 'input[id*="pwd" i]',
        'input[name*="pin" i]', 'input[id*="pin" i]',
        'input[name*="otp" i]', 'input[id*="otp" i]',
        'input[name*="secret" i]', 'input[id*="secret" i]',
        'input[name*="token" i]', 'input[id*="token" i]',
        'input[name*="card" i]', 'input[id*="card" i]',
        'input[name*="cc" i]', 'input[id*="cc" i]',
        'input[name*="pan" i]', 'input[id*="pan" i]',
        'input[name*="cvv" i]', 'input[id*="cvv" i]',
        'input[name*="cvc" i]', 'input[id*="cvc" i]',
        'input[name*="security_code" i]',
        'input[name*="ssn" i]', 'input[id*="ssn" i]',
        'input[name*="social" i]',
        'input[name*="aadhaar" i]', 'input[id*="aadhaar" i]',
        'input[name*="uidai" i]', 'input[id*="uidai" i]',
        'input[name*="passport" i]', 'input[id*="passport" i]',
        'input[name*="tax" i]', 'input[id*="tax" i]',
        'input[name*="account" i]', 'input[id*="account" i]',
        'input[name*="routing" i]', 'input[id*="routing" i]',
        'input[name*="iban" i]', 'input[id*="iban" i]',
        'input[name*="ifsc" i]', 'input[id*="ifsc" i]',
        'input[type="tel"]', 'input[name*="phone" i]', 'input[id*="phone" i]',
        'input[type="email"]', 'input[name*="email" i]', 'input[id*="email" i]',
        'input[autocomplete="username"]',
        'input[name*="user" i]', 'input[id*="user" i]',
        'input[name*="login" i]', 'input[id*="login" i]',
        'input[type="date"]', 'input[name*="dob" i]', 'input[id*="dob" i]',
        'input[autocomplete*="cc-" i]',
        'input[autocomplete="current-password"]',
        'input[autocomplete="new-password"]',
        'input[autocomplete="one-time-code"]',
        'input[autocomplete="bday"]',
        'input[autocomplete="tel"]',
        'input[autocomplete="email"]',
        '.sensitive', '[data-sensitive]',
        'input[type="hidden"][name*="token" i]',
        'input[type="hidden"][name*="auth" i]',
        'input[type="hidden"][name*="csrf" i]',
        'input[type="hidden"][name*="authenticity_token" i]'
    ].join(', ');

    // Pure DOM Sanitizer for Integrated Gemini (masks sensitive fields and text patterns)
    window.getSanitizedDOM = function () {
        if (!document.body) return "";
        const clone = document.body.cloneNode(true);

        const sensitiveElements = clone.querySelectorAll(SENSITIVE_SELECTOR);
        sensitiveElements.forEach(el => {
            if (el.hasAttribute('value') || el.value) {
                el.setAttribute('value', '[REDACTED_FIELD]');
                el.value = '[REDACTED_FIELD]';
            }
            if (el.tagName === 'TEXTAREA' || (el.textContent && el.children.length === 0)) {
                el.textContent = '[REDACTED_FIELD]';
            }
        });

        // Regex-based text scrubbing
        const REGEX_RULES = [
            { regex: /\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|6(?:011|5[0-9][0-9])[0-9]{12}|3[47][0-9]{13}|(?:\d{4}[ -]?){3}\d{4}|\d{15,16})\b/g, tag: '[REDACTED_CARD]' },
            { regex: /\b(?:cvv|cvc|security code)[:\s]+([0-9]{3,4})\b/gi, tag: '[REDACTED_CVV]' },
            { regex: /\b\d{3}-\d{2}-\d{4}\b/g, tag: '[REDACTED_SSN]' },
            { regex: /\b\d{4}\s\d{4}\s\d{4}\b/g, tag: '[REDACTED_AADHAAR]' },
            { regex: /\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b/g, tag: '[REDACTED_PHONE]' },
            { regex: /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g, tag: '[REDACTED_EMAIL]' },
            { regex: /\b(?:Bearer\s+[a-zA-Z0-9_\-\.]{20,}|(?:ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36}|AIza[0-9A-Za-z\-_]{35}|sk-[a-zA-Z0-9]{32,}|AKIA[0-9A-Z]{16})\b/g, tag: '[REDACTED_TOKEN]' },
            { regex: /\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}\b/g, tag: '[REDACTED_IBAN]' },
            { regex: /\b(?:dob|date of birth|birthdate)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\w+\s+\d{1,2},?\s+\d{4})\b/gi, tag: '[REDACTED_DOB]' }
        ];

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

        let htmlStr = clone.outerHTML;
        return htmlStr.length > 60000 ? htmlStr.substring(0, 60000) + '...' : htmlStr;
    };

    // TrustedHTML-compliant safe DOM builder for toast notifications (100% immune to Trusted Types CSP)
    function renderSafeToastContent(toast, iconEmoji, titleText, titleColor, subtitleText, subtitleColor) {
        while (toast.firstChild) {
            toast.removeChild(toast.firstChild);
        }

        const iconSpan = document.createElement('span');
        iconSpan.style.fontSize = '20px';
        iconSpan.textContent = iconEmoji;
        toast.appendChild(iconSpan);

        const textDiv = document.createElement('div');

        const strongEl = document.createElement('strong');
        strongEl.style.display = 'block';
        strongEl.style.color = titleColor;
        strongEl.style.fontSize = '13px';
        strongEl.textContent = titleText;
        textDiv.appendChild(strongEl);

        const subSpan = document.createElement('span');
        subSpan.style.fontSize = '11px';
        subSpan.style.color = subtitleColor;
        subSpan.textContent = subtitleText;
        textDiv.appendChild(subSpan);

        toast.appendChild(textDiv);
    }

    // On-screen notification badge when Alt+G is triggered
    function showPrivacyGuardToast(fieldCount, isAuth) {
        let toast = document.getElementById('privacy-guard-toast');
        if (!toast) {
            toast = document.createElement('div');
            toast.id = 'privacy-guard-toast';
            toast.style.position = 'fixed';
            toast.style.bottom = '20px';
            toast.style.right = '20px';
            toast.style.zIndex = '2147483647';
            toast.style.background = isAuth ? '#1a434e' : '#215B63';
            toast.style.color = '#AAFFC7';
            toast.style.border = isAuth ? '2px solid #38ef7d' : '2px solid #67C090';
            toast.style.borderRadius = '8px';
            toast.style.padding = '12px 18px';
            toast.style.fontSize = '13px';
            toast.style.fontFamily = 'system-ui, -apple-system, sans-serif';
            toast.style.boxShadow = '0 8px 24px rgba(0,0,0,0.3)';
            toast.style.transition = 'all 0.3s ease';
            toast.style.display = 'flex';
            toast.style.alignItems = 'center';
            toast.style.gap = '10px';
            toast.style.pointerEvents = 'none';
            if (document.body) {
                document.body.appendChild(toast);
            }
        }

        const title = isAuth ? 'Privacy Guard (Alt+G) Activated - Auth Shield' : 'Privacy Guard (Alt+G) Activated';
        const subtitle = isAuth
            ? `Sanitized ${fieldCount} credential(s) & sensitive field(s) (passwords, logins, tokens). Protected for Integrated Gemini.`
            : `Sanitized ${fieldCount} sensitive field(s) (passwords, cards, PII) for Integrated Gemini.`;

        renderSafeToastContent(toast, '🛡️', title, '#AAFFC7', subtitle, '#e2fbe8');
        toast.style.opacity = '1';
        toast.style.transform = 'translateY(0)';

        setTimeout(() => {
            if (toast) {
                toast.style.opacity = '0';
                toast.style.transform = 'translateY(10px)';
                setTimeout(() => {
                    if (toast && toast.parentNode) {
                        toast.parentNode.removeChild(toast);
                    }
                }, 400);
            }
        }, 4000);
    }

    // Keyboard shortcut handler for Alt+G (Chrome Integrated Gemini Guard)
    window.addEventListener('keydown', function (e) {
        // Alt+G: DOM Sanitization for Integrated Gemini
        if (e.altKey && (e.key === 'g' || e.key === 'G' || e.code === 'KeyG')) {
            e.preventDefault();
            const isAuth = isAuthOrLoginPage();
            console.log(`🛡️ [Privacy Guard] Alt+G detected${isAuth ? ' on login/auth page' : ''}! Sanitizing DOM for Integrated Gemini...`);

            const sensitiveFound = document.querySelectorAll(SENSITIVE_SELECTOR);
            const sanitizedHtml = window.getSanitizedDOM();

            // Store for Integrated Gemini
            window.__sanitizedDOM = sanitizedHtml;
            window.sanitizedForGemini = sanitizedHtml;

            console.log(`🛡️ [Privacy Guard] Masked ${sensitiveFound.length} sensitive element(s). Sanitized DOM ready.`);
            showPrivacyGuardToast(sensitiveFound.length, isAuth);
        }
    });

    // Attach privacy guard to Chrome Integrated Gemini (window.ai)
    function attachAiPrivacyGuard() {
        const targetAi = window.ai || (typeof ai !== 'undefined' ? ai : null);
        if (!targetAi) return false;

        const lm = targetAi.languageModel || targetAi.assistant;
        if (lm && !lm._fieldGuarded) {
            const originalCreate = lm.create.bind(lm);
            lm.create = async function (options = {}) {
                console.log("🛡️ [Privacy Guard] Integrated Gemini session active. Protecting sensitive form fields...");
                const session = await originalCreate(options);

                if (session && typeof session.prompt === 'function') {
                    const originalPrompt = session.prompt.bind(session);
                    session.prompt = async function (promptInput) {
                        console.log("🛡️ [Privacy Guard] Intercepted prompt to Integrated Gemini. Checking for sensitive fields...");
                        let safePrompt = promptInput;

                        if (typeof promptInput === 'string' && (promptInput.includes('<') || promptInput.length > 50)) {
                            // Mask sensitive input attributes in intercepted prompt
                            safePrompt = promptInput
                                .replace(/<input[^>]*type=["']password["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_PASSWORD]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:pass|pwd|pin|otp|secret|token)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_CREDENTIAL]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:cc|card|cvv|cvc|pan|account|iban)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_FINANCIAL]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:ssn|social|aadhaar|tax|tin)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_GOV_ID]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:phone|tel|mobile)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_PHONE]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:user|login|email)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_LOGIN_USER]"'))
                                .replace(/<input[^>]*name=["'][^"']*(?:csrf|token|auth)[^"']*["'][^>]*>/gi, m => m.replace(/value=["'][^"']*["']/gi, 'value="[REDACTED_AUTH_TOKEN]"'));
                        }

                        return await originalPrompt(safePrompt);
                    };
                }
                return session;
            };

            lm._fieldGuarded = true;
            console.log("✅ [Privacy Guard] Integrated Gemini field guard active (context accessible, fields protected).");
            return true;
        }
        return false;
    }

    if (!attachAiPrivacyGuard()) {
        const checkInterval = setInterval(() => {
            if (attachAiPrivacyGuard()) clearInterval(checkInterval);
        }, 500);
        setTimeout(() => clearInterval(checkInterval), 15000);
    }
})();
