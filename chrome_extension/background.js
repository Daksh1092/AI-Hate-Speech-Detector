const API_URL = "http://127.0.0.1:5000/moderate";

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === "moderateText") {
    fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ comments: msg.data })
    })
      .then(res => res.json())
      .then(data => {
        sendResponse({ ok: true, results: data.results || [] });
      })
      .catch(err => {
        console.error("❌ API Error:", err);
        sendResponse({ ok: false });
      });

    return true;
  }
});