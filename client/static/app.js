const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const playerListEl = document.getElementById("player-list");
const leaderboardEl = document.getElementById("leaderboard");
const timerEl = document.getElementById("timer");
const controlButtons = document.querySelectorAll(".control-btn");
const respawnBtn = document.getElementById("respawn-btn");
const nameOverlay = document.getElementById("name-overlay");
const nameForm = document.getElementById("name-form");
const nameInput = document.getElementById("name-input");
const rulesCard = document.getElementById("rules-card");

let state = {
  players: [],
  food: [],
  leaderboard: [],
  boardSize: { width: 60, height: 40 },
  elapsed: 0,
};
let playerId = null;
let socket = null;
let cellSize = 20;
let isAlive = true;
let canRespawn = false;
let lastScore = 0;
let audioCtx = null;
let boardSize = { width: 60, height: 40 };
let playerName = "";
const FOOD_STYLES = {
  regular: { color: "#facc15", glow: "#facc15" },
  bonus2: { color: "#38bdf8", glow: "#7dd3fc" },
  bonus5: { color: "#a855f7", glow: "#c084fc" },
  poison: { color: "#f43f5e", glow: "#fb7185" },
};

const savedName = localStorage.getItem("mpsnake:name");
if (savedName) {
  playerName = savedName;
  if (nameInput) {
    nameInput.value = savedName;
  }
}

nameForm?.addEventListener("submit", (event) => {
  event.preventDefault();
  const entered = (nameInput?.value || "").trim();
  if (!entered) {
    nameInput?.focus();
    return;
  }
  playerName = entered;
  localStorage.setItem("mpsnake:name", entered);
  nameOverlay?.classList.add("hidden");
  ensureAudio();
  connect();
});

window.addEventListener("keydown", (event) => {
  const target = event.target;
  if (
    target &&
    (target.tagName === "INPUT" ||
      target.tagName === "TEXTAREA" ||
      target.isContentEditable)
  ) {
    return;
  }
  const direction = mapKeyToDirection(event.key);
  if (direction) {
    event.preventDefault();
    playClickSound();
    sendDirection(direction);
  }
});

controlButtons.forEach((btn) =>
  btn.addEventListener("pointerdown", () => {
    const direction = btn.dataset.direction;
    if (!direction) return;
    playClickSound();
    sendDirection(direction);
  })
);

respawnBtn?.addEventListener("click", () => {
  if (!canRespawn) return;
  playClickSound();
  sendRespawn();
});

window.addEventListener("resize", () => {
  resizeCanvas();
  syncRulesCard();
});
["pointerdown", "keydown"].forEach((evt) =>
  window.addEventListener(
    evt,
    () => {
      ensureAudio();
    },
    { once: true }
  )
);

function ensureAudio() {
  if (!window.AudioContext) return;
  if (!audioCtx) {
    audioCtx = new AudioContext();
  }
  if (audioCtx.state === "suspended") {
    audioCtx.resume();
  }
}

function playTone(frequency, duration, type = "sine", gainValue = 0.15) {
  if (!audioCtx) {
    ensureAudio();
  }
  if (!audioCtx) return;
  const oscillator = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  oscillator.type = type;
  oscillator.frequency.value = frequency;
  gain.gain.value = gainValue;
  oscillator.connect(gain);
  gain.connect(audioCtx.destination);
  oscillator.start();
  gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration);
  oscillator.stop(audioCtx.currentTime + duration);
}

function playClickSound() {
  playTone(420, 0.08, "square", 0.12);
}

function playFoodSound() {
  playTone(640, 0.15, "sawtooth", 0.2);
}

function playBonusSound() {
  playTone(520, 0.12, "triangle", 0.18);
}

function playMegaSound() {
  playTone(760, 0.18, "sawtooth", 0.22);
}

function playPoisonSound() {
  playTone(160, 0.2, "square", 0.2);
}

function playDeathSound() {
  playTone(220, 0.2, "triangle", 0.2);
  setTimeout(() => playTone(150, 0.25, "sine", 0.15), 120);
}

function connect() {
  if (!playerName) {
    statusEl.textContent = "Enter a name to join the arena.";
    return;
  }
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.close(1000, "reconnecting");
  }
  const wsScheme = location.protocol === "https:" ? "wss" : "ws";
  const encodedName = encodeURIComponent(playerName.slice(0, 24));
  socket = new WebSocket(`${wsScheme}://${location.host}/ws?name=${encodedName}`);

  socket.onopen = () => (statusEl.textContent = "Linked to arena. Good luck!");
  socket.onclose = () => (statusEl.textContent = "Connection closed. Refresh to rejoin.");
  socket.onerror = () => (statusEl.textContent = "WebSocket error detected.");

  socket.onmessage = (event) => {
    const payload = JSON.parse(event.data);
    if (payload.type === "welcome") {
      playerId = payload.playerId;
    } else if (payload.type === "state") {
      state = payload;
      boardSize = payload.boardSize || boardSize;
      resizeCanvas();
      draw();
      renderPlayers();
      renderLeaderboard();
      updateTimer(payload.elapsed);
      handleEvents(payload.events);
      handleScoreAndStatus();
    } else if (payload.type === "eliminated") {
      isAlive = false;
      canRespawn = true;
      if (respawnBtn) {
        respawnBtn.disabled = false;
      }
      statusEl.textContent = "You were vaporized. Hit respawn to rejoin.";
      playDeathSound();
    } else if (payload.type === "respawned") {
      isAlive = true;
      canRespawn = false;
      if (respawnBtn) {
        respawnBtn.disabled = true;
      }
      lastScore = 0;
      statusEl.textContent = "Back in the arena!";
    }
  };
}

function mapKeyToDirection(key) {
  switch (key.toLowerCase()) {
    case "arrowup":
    case "w":
      return "up";
    case "arrowdown":
    case "s":
      return "down";
    case "arrowleft":
    case "a":
      return "left";
    case "arrowright":
    case "d":
      return "right";
    default:
      return null;
  }
}

function sendDirection(direction) {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    return;
  }
  socket.send(JSON.stringify({ type: "direction", payload: direction }));
}

function sendRespawn() {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    return;
  }
  socket.send(JSON.stringify({ type: "respawn" }));
  if (respawnBtn) {
    respawnBtn.disabled = true;
  }
}

function resizeCanvas() {
  if (!boardSize) return;
  const wrapper = document.querySelector(".game-wrapper");
  if (!wrapper) return;
  const maxWidth = wrapper.clientWidth - 40;
  const maxHeight = wrapper.clientHeight - 40;
  const sizeByWidth = Math.floor(maxWidth / boardSize.width);
  const sizeByHeight = Math.floor(maxHeight / boardSize.height);
  const nextSize = Math.max(10, Math.min(28, Math.min(sizeByWidth, sizeByHeight)));
  if (!Number.isFinite(nextSize) || nextSize <= 0) {
    return;
  }
  cellSize = nextSize;
  const pixelWidth = boardSize.width * cellSize;
  const pixelHeight = boardSize.height * cellSize;
  canvas.width = pixelWidth;
  canvas.height = pixelHeight;
  canvas.style.width = `${pixelWidth}px`;
  canvas.style.height = `${pixelHeight}px`;
}

function syncRulesCard() {
  if (!rulesCard) return;
  if (window.innerHeight < 800) {
    rulesCard.removeAttribute("open");
  } else {
    rulesCard.setAttribute("open", "open");
  }
}


function draw() {
  ctx.fillStyle = "#010b13";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.strokeStyle = "rgba(16, 185, 129, 0.08)";
  for (let x = 0; x <= canvas.width; x += cellSize) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, canvas.height);
    ctx.stroke();
  }
  for (let y = 0; y <= canvas.height; y += cellSize) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(canvas.width, y);
    ctx.stroke();
  }

  state.food.forEach((food) => {
    if (Array.isArray(food)) {
      const [x, y] = food;
      const style = FOOD_STYLES.regular;
      ctx.fillStyle = style.color;
      ctx.shadowColor = style.glow;
      ctx.shadowBlur = 8;
      ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize);
      return;
    }
    const [x, y] = food.pos;
    const style = FOOD_STYLES[food.kind] || FOOD_STYLES.regular;
    ctx.fillStyle = style.color;
    ctx.shadowColor = style.glow;
    ctx.shadowBlur = 8;
    ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize);
  });
  ctx.shadowBlur = 0;

  state.players.forEach((player) => {
    ctx.fillStyle = player.color;
    player.body.forEach(([x, y], index) => {
      ctx.globalAlpha = index === 0 ? 1 : 0.85;
      ctx.fillRect(
        x * cellSize + 1,
        y * cellSize + 1,
        cellSize - 2,
        cellSize - 2
      );
    });
    ctx.globalAlpha = 1;
  });
}

function renderPlayers() {
  if (!playerListEl) return;
  if (!state.players.length) {
    playerListEl.innerHTML = "<li class=\"player-row\">Waiting for pilots...</li>";
    return;
  }

  playerListEl.innerHTML = state.players
    .map((player) => {
      const isMe = player.id === playerId;
      return `
        <li class="player-row ${isMe ? "me" : ""}">
          <span class="player-name">
            <span class="color-dot" style="background:${player.color}"></span>
            ${player.name}
          </span>
          <span>${player.score} pts${isMe ? "" : ""}</span>
        </li>`;
    })
    .join("");
}

function renderLeaderboard() {
  if (!leaderboardEl) return;
  const entries = state.leaderboard || [];
  if (!entries.length) {
    leaderboardEl.innerHTML = "<li>No scores yet.</li>";
    return;
  }
  leaderboardEl.innerHTML = entries
    .map(
      (entry) => `
        <li>
          <span>${entry.name}</span>
          <span>${entry.score} pts</span>
        </li>`
    )
    .join("");
}

function updateTimer(elapsedSeconds = 0) {
  if (!timerEl) return;
  const totalSeconds = Math.max(0, Math.floor(elapsedSeconds));
  const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, "0");
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  timerEl.textContent = `${minutes}:${seconds}`;
}

function handleEvents(events = {}) {
  if (!playerId || !events) return;
  const event = events[playerId];
  if (!event) return;
  if (event === "regular") {
    playFoodSound();
  } else if (event === "bonus2") {
    playBonusSound();
  } else if (event === "bonus5") {
    playMegaSound();
  } else if (event === "poison") {
    playPoisonSound();
  }
}

function handleScoreAndStatus() {
  const me = state.players.find((player) => player.id === playerId);
  if (me) {
    lastScore = me.score;
    isAlive = true;
    canRespawn = false;
    if (respawnBtn) {
      respawnBtn.disabled = true;
    }
  } else if (playerId && isAlive) {
    // Player removed but server hasn't sent eliminated yet
    isAlive = false;
    canRespawn = true;
    if (respawnBtn) {
      respawnBtn.disabled = false;
    }
    statusEl.textContent = "You were vaporized. Hit respawn to rejoin.";
  }
}

resizeCanvas();
syncRulesCard();
if (!playerName) {
  nameOverlay?.classList.remove("hidden");
  nameInput?.focus();
} else {
  nameOverlay?.classList.add("hidden");
  connect();
}
