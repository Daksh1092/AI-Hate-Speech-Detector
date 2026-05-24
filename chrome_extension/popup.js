const activateBtn = document.getElementById("activateBtn");
const deactivateBtn = document.getElementById("deactivateBtn");
const scanBtn = document.getElementById("scanBtn");
const status = document.getElementById("status");

function send(action) {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    chrome.tabs.sendMessage(tabs[0].id, { action });
  });
}

activateBtn.onclick = () => {
  send("activateModeration");
  status.innerText = "Activated ✅";
};

deactivateBtn.onclick = () => {
  send("deactivateModeration");
  status.innerText = "Stopped ⛔";
};

scanBtn.onclick = () => {
  send("scanNow");
  status.innerText = "Scanning 🔍";
};