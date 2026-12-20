(() => {
  const feedback = document.getElementById("feedback");
  const statusDot = document.getElementById("status-dot");
  const hintFull = document.getElementById("hint-full");
  const hintSubs = document.getElementById("hint-subs");
  const modeButtons = document.querySelectorAll(".mode-btn");

  const HINTS = {
    vlc: { full: "F", subs: "V" },
    kmplayer: { full: "Alt+Enter", subs: "Alt+X" },
    chrome: { full: "F", subs: "C" },
  };

  let player = localStorage.getItem("couch_player") || "vlc";
  if (!HINTS[player]) player = "vlc";

  function applyPlayerUI() {
    modeButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.player === player);
    });
    hintFull.textContent = HINTS[player].full;
    hintSubs.textContent = HINTS[player].subs;
  }

  modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      player = btn.dataset.player;
      localStorage.setItem("couch_player", player);
      applyPlayerUI();
      if (navigator.vibrate) navigator.vibrate(15);
      feedback.textContent = `Mode: ${btn.textContent}`;
    });
  });

  let clearTimer = null;
  async function sendAction(action) {
    if (navigator.vibrate) navigator.vibrate(action === "play_pause" ? 30 : 18);
    try {
      const res = await fetch("/api/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, player }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || "Failed");
      statusDot.classList.remove("error");
      feedback.textContent = `Sent: ${data.sent}`;
    } catch {
      statusDot.classList.add("error");
      feedback.textContent = "Disconnected — check Wi-Fi";
    }
    clearTimeout(clearTimer);
    clearTimer = setTimeout(() => {
      feedback.textContent = "Ready";
    }, 1800);
  }

  document.querySelectorAll("[data-action]").forEach((btn) => {
    btn.addEventListener("click", () => sendAction(btn.dataset.action));
  });

  applyPlayerUI();
})();
