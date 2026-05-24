// ========================================
// AI Moderator - FINAL WORKING VERSION
// ========================================

console.log("🧠 AI Moderator Running");

// ---------------- CONFIG ----------------
const API_URL = "http://127.0.0.1:5000/moderate";
const CONFIDENCE_THRESHOLD = 0.35; // lowered for real-world detection
const MAX_BATCH = 20;

let moderationEnabled = true;
let processedItems = new Set();

// ---------------- STYLES ----------------
const style = document.createElement("style");
style.textContent = `
.ai-container {
  position: relative;
  display: inline-block;
}

.ai-blurred {
  filter: blur(8px);
  opacity: 0.6;
  cursor: pointer;
}

.ai-warning {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(220, 38, 38, 0.9);
  color: white;
  padding: 6px 10px;
  border-radius: 6px;
  font-size: 12px;
  z-index: 9999;
}

.ai-revealed {
  filter: none !important;
  opacity: 1 !important;
}
`;
document.head.appendChild(style);

// ---------------- SAFE ENCODER ----------------
function safeEncode(str) {
  try {
    return btoa(unescape(encodeURIComponent(str))).slice(0, 25);
  } catch {
    return Math.random().toString(36).substring(2, 10);
  }
}

// ---------------- TEXT COLLECTOR (FIXED FOR INSTAGRAM) ----------------
function collectTextBlocks() {
  const elements = document.querySelectorAll(`
    span,
    div[dir="auto"],
    div[role="gridcell"],
    div[class*="message"],
    div[class*="chat"]
  `);

  let blocks = [];

  elements.forEach(el => {
    try {
      if (el.closest(".ai-container")) return;

      const text = el.textContent?.trim();
      if (!text || text.length < 5 || text.length > 300) return;

      const id = safeEncode(text);

      if (!processedItems.has(id)) {
        blocks.push({ id, element: el, text });
      }
    } catch {}
  });

  console.log(`🧩 Found ${blocks.length} blocks`);
  return blocks.slice(0, MAX_BATCH);
}

// ---------------- BLUR FUNCTION ----------------
function blurElement(el, confidence) {
  if (!el || el.classList.contains("ai-blurred")) return;

  const wrapper = document.createElement("span");
  wrapper.className = "ai-container";

  el.parentNode.insertBefore(wrapper, el);
  wrapper.appendChild(el);

  el.classList.add("ai-blurred");

  const warn = document.createElement("div");
  warn.className = "ai-warning";
  warn.innerText = `⚠ Hate (${Math.round(confidence * 100)}%)`;

  wrapper.appendChild(warn);

  el.onclick = () => {
    el.classList.add("ai-revealed");
    warn.remove();
  };

  console.log("🚫 BLURRED:", textPreview(el.textContent));
}

// ---------------- HELPER ----------------
function textPreview(t) {
  return t.length > 50 ? t.slice(0, 50) + "..." : t;
}

// ---------------- HYBRID MODERATION ----------------
function isRuleBasedToxic(text) {
  const toxicWords = [
    "ugly", "idiot", "stupid", "hate", "kill",
    "dumb", "loser", "trash", "shut up"
  ];

  text = text.toLowerCase();
  return toxicWords.some(word => text.includes(word));
}

// ---------------- API CALL ----------------
async function moderateTextBlocks(blocks) {
  try {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        comments: blocks.map(b => ({ id: b.id, text: b.text }))
      })
    });

    if (!res.ok) throw new Error(res.status);

    const data = await res.json();

    console.log("📦 API RESPONSE:", data);

    if (data.results) {
      data.results.forEach(r => {
        console.log("➡️ Result:", r);

        const blk = blocks.find(b => b.id === r.id);
        if (!blk) return;

        // handle all formats
        const isHate =
          r.is_hate === true ||
          r.label === "Hate Speech/Bullying" ||
          r.prediction === 1;

        const confidence = r.confidence || 0.5;

        // hybrid logic (ML + rule-based)
        if (
          (isHate && confidence >= CONFIDENCE_THRESHOLD) ||
          isRuleBasedToxic(blk.text)
        ) {
          blurElement(blk.element, confidence);
        }

        processedItems.add(r.id);
      });
    }

  } catch (err) {
    console.error("❌ API ERROR:", err);
  }
}

// ---------------- SCAN ----------------
function scanPage() {
  if (!moderationEnabled) return;

  const blocks = collectTextBlocks();
  if (blocks.length > 0) {
    moderateTextBlocks(blocks);
  }
}

// ---------------- MESSAGE LISTENER ----------------
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {

  if (msg.action === "ping") {
    sendResponse({ status: "alive" });
    return true;
  }

  if (msg.action === "activateModeration") {
    moderationEnabled = true;
    scanPage();
    sendResponse({ ok: true });
    return true;
  }

  if (msg.action === "deactivateModeration") {
    moderationEnabled = false;
    sendResponse({ ok: true });
    return true;
  }

  if (msg.action === "scanNow") {
    scanPage();
    sendResponse({ ok: true });
    return true;
  }
});

// ---------------- AUTO RUN ----------------
setTimeout(scanPage, 3000);
setInterval(scanPage, 15000);

// ---------------- OBSERVER ----------------
const observer = new MutationObserver(() => {
  if (moderationEnabled) {
    setTimeout(scanPage, 1200);
  }
});

observer.observe(document.body, {
  childList: true,
  subtree: true
});