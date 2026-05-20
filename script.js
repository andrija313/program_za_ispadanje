const TOTAL_PLAYERS = 32;
const ROUND_TITLES = {
  2: "Final",
  4: "Semifinals",
  8: "Quarterfinals",
  16: "Round of 16",
  32: "Round of 32",
  64: "Round of 64",
};

const playerListEl = document.getElementById("playerList");
const startButton = document.getElementById("startButton");
const resetButton = document.getElementById("resetButton");
const savePdfButton = document.getElementById("savePdfButton");
const playerAEl = document.getElementById("playerA");
const playerBEl = document.getElementById("playerB");
const scoreInput = document.getElementById("scoreInput");
const scoreButton = document.getElementById("scoreButton");
const statusBox = document.getElementById("statusBox");
const bracketGrid = document.getElementById("bracketGrid");
const historyList = document.getElementById("historyList");

let playerInputs = [];
let tournament = null;

function createPlayerInputs() {
  playerListEl.innerHTML = "";
  playerInputs = [];

  for (let i = 0; i < TOTAL_PLAYERS; i += 1) {
    const input = document.createElement("input");
    input.type = "text";
    input.placeholder = `${i + 1}. Igrač`;
    input.style.width = "100%";
    input.style.padding = "8px 12px";
    input.style.marginBottom = "6px";
    input.style.border = "1px solid #cbd5e1";
    input.style.borderRadius = "8px";
    input.style.background = "white";

    input.addEventListener("keypress", (event) => {
      if (event.key === "Enter" && input.value.trim()) {
        const name = input.value.trim();
        createDraggableTag(name, input);
        input.value = "";
        input.placeholder = `${i + 1}. Igrač`;
        renderBracketPreview();
      }
    });

    playerListEl.appendChild(input);
    playerInputs.push(input);
  }
}

function downloadBracketPdf() {
  const activeTournament = tournament || createTournament(getOrderedPreviewPlayers());
  const players = activeTournament.players;
  if (!players || players.length === 0) {
    statusBox.textContent = "Nema igrača za izvoz u PDF.";
    return;
  }

  const jsPDFConstructor = window.jspdf?.jsPDF || window.jsPDF;
  if (!jsPDFConstructor) {
    statusBox.textContent = "Greška: jsPDF nije učitan.";
    return;
  }
  const doc = new jsPDFConstructor({ orientation: "landscape", unit: "pt", format: "a4" });
  const margin = 40;
  const pageWidth = doc.internal.pageSize.getWidth();
  const lineHeight = 18;
  let y = margin;

  doc.setFontSize(18);
  doc.text("Ždrijeb turnira", margin, y);
  doc.setFontSize(10);
  doc.text(`Datum: ${new Date().toLocaleString()}`, pageWidth - margin, y, { align: "right" });
  y += 28;

  const rounds = activeTournament.rounds;
  const roundWidth = Math.max(140, (pageWidth - margin * 2) / Math.max(rounds.length, 1));

  rounds.forEach((roundPlayers, roundIndex) => {
    const x = margin + roundIndex * roundWidth;
    doc.setFontSize(12);
    doc.text(getRoundTitle(roundPlayers.length), x, y);
    let rowY = y + 18;
    const matchCount = roundPlayers.length / 2;
    for (let matchIndex = 0; matchIndex < matchCount; matchIndex += 1) {
      const p1 = roundPlayers[matchIndex * 2] || "---";
      const p2 = roundPlayers[matchIndex * 2 + 1] || "---";
      doc.setFontSize(10);
      doc.text(`${p1} vs ${p2}`, x, rowY);
      rowY += lineHeight;
    }
  });

  y += 20 + rounds[0].length / 2 * lineHeight;
  doc.setFontSize(12);
  doc.text("Povijest mečeva:", margin, y);
  y += 18;

  if (activeTournament.history && activeTournament.history.length) {
    activeTournament.history.forEach((entry) => {
      const text = `${entry.p1} vs ${entry.p2} [${entry.score}] → ${entry.winner}`;
      if (y > doc.internal.pageSize.getHeight() - margin) {
        doc.addPage();
        y = margin;
      }
      doc.setFontSize(10);
      doc.text(text, margin, y);
      y += lineHeight;
    });
  } else {
    doc.setFontSize(10);
    doc.text("Još nema odigranih mečeva.", margin, y);
  }

  doc.save("turnir-zdrijeb.pdf");
  statusBox.textContent = "PDF je spremljen.";
}

function updatePlayerTags() {
  const losers = new Set();
  tournament.history.forEach((h) => {
    if (h.loser) losers.add(h.loser);
  });

  const tags = document.querySelectorAll(".player-tag");
  tags.forEach((tag) => {
    const playerName = tag.textContent.trim();
    if (losers.has(playerName)) {
      tag.style.textDecoration = "line-through";
      tag.style.opacity = "0.5";
      tag.style.cursor = "not-allowed";
    } else {
      tag.style.textDecoration = "none";
      tag.style.opacity = "1";
      tag.style.cursor = "grab";
    }
  });
}

function createDraggableTag(name, targetInput) {
  const tag = document.createElement("div");
  tag.className = "player-tag";
  tag.textContent = name;
  tag.draggable = true;
  tag.dataset.player = name;

  tag.addEventListener("dragstart", (e) => {
    if (tournament && new Set(tournament.history.map((h) => h.loser)).has(name)) {
      e.preventDefault();
      return;
    }
    tag.classList.add("dragging");
    e.dataTransfer.effectAllowed = "copy";
    e.dataTransfer.setData("text/plain", name);
  });

  tag.addEventListener("dragend", () => {
    tag.classList.remove("dragging");
  });

  targetInput.before(tag);
}

function parseScore(text) {
  const match = text.trim().match(/^(\d+)\s*[\/-]\s*(\d+)$/);
  if (!match) return null;
  const a = Number(match[1]);
  const b = Number(match[2]);
  if (a === b) return null;
  if (a !== 11 && b !== 11) return null;
  if ((a === 11 && b >= 11) || (b === 11 && a >= 11)) return null;
  return { a, b, winnerIndex: a === 11 ? 0 : 1 };
}

function isPowerOfTwo(value) {
  return value >= 2 && (value & (value - 1)) === 0;
}

function getRoundTitle(size) {
  return ROUND_TITLES[size] || `Round of ${size}`;
}

function getPlayerTags() {
  return Array.from(document.querySelectorAll(".player-tag")).map((tag) => tag.textContent.trim()).filter(Boolean);
}

function getSelectedMatchPlayers() {
  const first = playerAEl.textContent.trim();
  const second = playerBEl.textContent.trim();
  if (first === "-" || second === "-" || !first || !second || first === second) {
    return null;
  }
  return [first, second];
}

function getOrderedPreviewPlayers() {
  const tags = getPlayerTags();
  const selected = getSelectedMatchPlayers();
  if (!selected) return tags;
  const [first, second] = selected;
  if (!tags.includes(first) || !tags.includes(second)) return tags;
  const remaining = tags.filter((name) => name !== first && name !== second);
  return [first, second, ...remaining];
}

function createTournament(players) {
  const rounds = [players];
  while (rounds[rounds.length - 1].length > 1) {
    rounds.push(Array(rounds[rounds.length - 1].length / 2).fill(""));
  }

  return {
    players,
    rounds,
    currentRound: 0,
    currentMatch: 0,
    winners: [],
    history: [],
    finished: false,
  };
}

function getCurrentMatch() {
  if (!tournament || tournament.finished) return null;
  const roundPlayers = tournament.rounds[tournament.currentRound];
  const index = tournament.currentMatch * 2;
  if (index + 1 >= roundPlayers.length) return null;
  return [roundPlayers[index], roundPlayers[index + 1]];
}

function updateMatchView() {
  if (!tournament) return;

  if (tournament.finished) {
    playerAEl.textContent = "-";
    playerBEl.textContent = "-";
    const winner = tournament.winners[0] || tournament.rounds[tournament.rounds.length - 1][0] || "-";
    statusBox.textContent = `Turnir je završio. Pobjednik: ${winner}`;
    scoreButton.disabled = true;
    scoreInput.disabled = true;
    return;
  }

  const currentMatch = getCurrentMatch();
  if (!currentMatch) {
    playerAEl.textContent = "-";
    playerBEl.textContent = "-";
    statusBox.textContent = "Nema aktivnog meča."
    scoreButton.disabled = true;
    return;
  }

  playerAEl.textContent = currentMatch[0];
  playerBEl.textContent = currentMatch[1];
  const roundSize = tournament.rounds[tournament.currentRound].length;
  statusBox.textContent = `Runda: ${getRoundTitle(roundSize)} | Meč ${tournament.currentMatch + 1} od ${roundSize / 2}`;
  scoreButton.disabled = false;
  scoreInput.disabled = false;
  scoreInput.focus();
}

function setCurrentMatchPlayer(slotIndex, name) {
  if (!tournament || tournament.finished) return false;
  const roundPlayers = tournament.rounds[tournament.currentRound];
  const currentIndex = tournament.currentMatch * 2 + slotIndex;
  const oldName = roundPlayers[currentIndex];
  if (name === oldName) return false;

  const existingIndex = roundPlayers.indexOf(name);
  if (existingIndex !== -1 && existingIndex !== currentIndex) {
    roundPlayers[existingIndex] = oldName;
  }
  roundPlayers[currentIndex] = name;
  return true;
}

function setupMatchDropZones() {
  [playerAEl, playerBEl].forEach((el) => {
    el.addEventListener("dragover", (e) => {
      e.preventDefault();
      e.dataTransfer.dropEffect = "copy";
      el.classList.add("drag-over");
    });

    el.addEventListener("dragleave", () => {
      el.classList.remove("drag-over");
    });

    el.addEventListener("drop", (e) => {
      e.preventDefault();
      el.classList.remove("drag-over");
      const name = e.dataTransfer.getData("text/plain");
      if (!name || !name.trim()) return;
      el.textContent = name;
      if (tournament && !tournament.finished) {
        const slotIndex = el.id === "playerA" ? 0 : 1;
        setCurrentMatchPlayer(slotIndex, name);
        renderBracket();
        updateMatchView();
      } else {
        renderBracketPreview();
      }
    });
  });
}

function renderBracket(tourney = null) {
  bracketGrid.innerHTML = "";
  const activeTournament = tourney || tournament;
  const losers = new Set();

  if (activeTournament && activeTournament.history) {
    activeTournament.history.forEach((h) => losers.add(h.loser));
  }

  const rounds = activeTournament ? activeTournament.rounds : [];
  rounds.forEach((roundPlayers, roundIndex) => {
    const column = document.createElement("div");
    column.className = "round-column";

    const title = document.createElement("h3");
    const roundSize = roundPlayers.length;
    title.textContent = getRoundTitle(roundSize);
    column.appendChild(title);

    const matchCount = roundPlayers.length / 2;
    for (let i = 0; i < matchCount; i += 1) {
      const matchBox = document.createElement("div");
      matchBox.className = "match-box";
      const player1 = document.createElement("div");
      const p1Name = roundPlayers[i * 2] || "---";
      player1.className = `player-name ${roundPlayers[i * 2] ? "" : "empty"}`;
      if (losers.has(p1Name)) {
        player1.style.textDecoration = "line-through";
        player1.style.opacity = "0.5";
      }
      player1.textContent = p1Name;
      const player2 = document.createElement("div");
      const p2Name = roundPlayers[i * 2 + 1] || "---";
      player2.className = `player-name ${roundPlayers[i * 2 + 1] ? "" : "empty"}`;
      if (losers.has(p2Name)) {
        player2.style.textDecoration = "line-through";
        player2.style.opacity = "0.5";
      }
      player2.textContent = p2Name;
      matchBox.append(player1, player2);
      column.appendChild(matchBox);
    }

    bracketGrid.appendChild(column);
  });

  if (activeTournament && activeTournament.finished) {
    const finalColumn = document.createElement("div");
    finalColumn.className = "round-column";
    const title = document.createElement("h3");
    title.textContent = "Winner";
    finalColumn.appendChild(title);
    const winnerBox = document.createElement("div");
    winnerBox.className = "match-box";
    const winnerName = document.createElement("div");
    winnerName.className = "player-name";
    winnerName.textContent = activeTournament.rounds[activeTournament.currentRound][0] || "---";
    winnerBox.appendChild(winnerName);
    finalColumn.appendChild(winnerBox);
    bracketGrid.appendChild(finalColumn);
  }
}

function renderBracketPreview() {
  const previewPlayers = getOrderedPreviewPlayers();
  if (!previewPlayers.length) {
    bracketGrid.innerHTML = "";
    return;
  }
  const previewTournament = createTournament(previewPlayers);
  renderBracket(previewTournament);
}

function renderHistory() {
  historyList.innerHTML = "";
  tournament.history.forEach((entry) => {
    const item = document.createElement("div");
    item.className = "history-item";
    const score = entry.score || "N/A";
    item.textContent = `${entry.p1} vs ${entry.p2} [${score}] → ${entry.winner}`;
    historyList.appendChild(item);
  });
}

function advanceMatch(winner, scoreStr) {
  tournament.winners.push(winner);
  const roundPlayers = tournament.rounds[tournament.currentRound];
  const p1 = roundPlayers[tournament.currentMatch * 2];
  const p2 = roundPlayers[tournament.currentMatch * 2 + 1];
  const loser = winner === p1 ? p2 : p1;
  
  tournament.history.push({
    p1,
    p2,
    score: scoreStr,
    winner,
    loser
  });

  tournament.currentMatch += 1;
  if (tournament.currentMatch >= roundPlayers.length / 2) {
    const nextRoundIndex = tournament.currentRound + 1;
    if (nextRoundIndex < tournament.rounds.length) {
      tournament.rounds[nextRoundIndex] = [...tournament.winners];
    }
    if (tournament.winners.length === 1) {
      tournament.finished = true;
      tournament.rounds[tournament.currentRound + 1] = tournament.winners;
    } else {
      tournament.currentRound += 1;
      tournament.currentMatch = 0;
      tournament.winners = [];
    }
  }
}

function handleScoreSubmit() {
  const score = parseScore(scoreInput.value);
  if (!score) {
    statusBox.textContent = "Nevažeći rezultat. Upotrijebi format 11/5 ili 11-5.";
    return;
  }

  const current = getCurrentMatch();
  if (!current) return;
  const winner = score.winnerIndex === 0 ? current[0] : current[1];
  const scoreStr = scoreInput.value.trim();
  advanceMatch(winner, scoreStr);
  scoreInput.value = "";
  renderBracket();
  renderHistory();
  updatePlayerTags();
  if (tournament.finished) {
    statusBox.textContent = `\u2705 Turnir je završio! Pobitelj: ${winner}`;
  } else {
    statusBox.textContent = `Meč je završio. Sljeдеći meč...`;
  }
  setTimeout(() => {
    updateMatchView();
  }, 800);
}

function startTournament() {
  const players = getOrderedPreviewPlayers();
  if (players.length < 2) {
    statusBox.textContent = "Unesite barem 2 igrača prije pokretanja turnira.";
    return;
  }
  if (!isPowerOfTwo(players.length)) {
    statusBox.textContent = "Unesite broj igrača koji je potencija broja 2 (2, 4, 8, 16, 32...).";
    return;
  }

  tournament = createTournament(players);
  startButton.disabled = true;
  scoreButton.disabled = false;
  scoreInput.disabled = false;

  renderBracket();
  renderHistory();
  updateMatchView();
}

function resetTournament() {
  tournament = null;
  startButton.disabled = false;
  scoreButton.disabled = true;
  scoreInput.disabled = true;
  scoreInput.value = "";
  statusBox.textContent = "Unesite imena igrača u polje s lijeve strane, pritisnite Enter, pa pritisnite Start turnira.";
  bracketGrid.innerHTML = "";
  historyList.innerHTML = "";
  playerAEl.textContent = "-";
  playerBEl.textContent = "-";
  document.querySelectorAll(".player-tag").forEach((tag) => tag.remove());
  renderBracketPreview();
}

startButton.addEventListener("click", startTournament);
resetButton.addEventListener("click", resetTournament);
scoreButton.addEventListener("click", handleScoreSubmit);
scoreInput.addEventListener("keypress", (event) => {
  if (event.key === "Enter") {
    handleScoreSubmit();
  }
});
savePdfButton.addEventListener("click", downloadBracketPdf);

createPlayerInputs();
setupMatchDropZones();
resetTournament();
