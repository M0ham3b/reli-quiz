// ─── 1. Theme ────────────────────────────────────────────────────────────────
(function initTheme() {
  const stored = localStorage.getItem("religiquiz-theme");
  if (stored) {
    document.documentElement.dataset.theme = stored;
  } else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
    document.documentElement.dataset.theme = "dark";
  }

  document.querySelector("[data-theme-toggle]")?.addEventListener("click", () => {
    const isDark = document.documentElement.dataset.theme === "dark";
    const next = isDark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("religiquiz-theme", next);
  });
})();

// ─── 2. Utilities ─────────────────────────────────────────────────────────────
function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

// ─── 3. View Navigation ───────────────────────────────────────────────────────
function navigateTo(viewId) {
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("is-active"));
  const target = document.getElementById(viewId);
  if (!target) return;
  target.classList.add("is-active");
  // Brief animation class – remove after transition completes
  target.classList.add("is-entering");
  target.addEventListener("animationend", () => target.classList.remove("is-entering"), { once: true });
  // Update URL hash for back-button support
  history.pushState(null, "", "#" + viewId);
}

document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-action]");
  if (!btn) return;
  const action = btn.dataset.action;

  if (action === "go-landing") {
    navigateTo("view-landing");
  } else if (action === "go-category") {
    navigateTo("view-category");
  } else if (action === "go-select") {
    navigateTo("view-select");
    renderBooksView();
  }
});

// ─── 4. History (localStorage) ───────────────────────────────────────────────
const HISTORY_KEY = "religiquiz_history";
const MAX_HISTORY = 50;

function getHistory() {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
  } catch { return []; }
}

function saveToHistory(entry) {
  const history = getHistory();
  history.unshift(entry);
  if (history.length > MAX_HISTORY) history.length = MAX_HISTORY;
  localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
}

function renderHistory() {
  const container = document.querySelector("[data-history-root]");
  if (!container) return;
  const history = getHistory();

  if (history.length === 0) {
    container.innerHTML = '<p class="state-card">Noch keine Quiz-Ergebnisse vorhanden.</p>';
    return;
  }

  container.innerHTML = history.slice(0, 10).map((entry) => `
    <div class="history-item ${entry.percentage >= 80 ? "is-correct" : entry.percentage >= 50 ? "" : "is-incorrect"}">
      <div class="history-item__header">
        <span class="history-item__title">${escapeHtml(entry.chapter_title)}</span>
        <span class="history-item__score">${entry.percentage}%</span>
      </div>
      <span class="history-item__meta">${entry.score_awarded}/${entry.score_max} Punkte · ${entry.date}</span>
    </div>
  `).join("");
}

function clearHistory() {
  localStorage.removeItem(HISTORY_KEY);
  renderHistory();
}

document.querySelector("[data-clear-history]")?.addEventListener("click", () => {
  if (confirm("Verlauf wirklich loeschen?")) clearHistory();
});

// ─── 5. Catalog ───────────────────────────────────────────────────────────────
let catalogData = null;
// chapterId -> chapter object
let chapterIndex = new Map();

async function loadCatalog() {
  try {
    const response = await fetch("/api/v1/catalog");
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "Katalog konnte nicht geladen werden.");
    }

    catalogData = payload.books;

    // Update landing stat cards
    const bookCount = catalogData.length;
    const chapterCount = catalogData.reduce((s, b) => s + b.chapters.length, 0);
    const questionCount = catalogData.reduce((s, b) => s + b.available_question_count, 0);

    const el = (metric) => document.querySelector(`[data-metric="${metric}"]`);
    if (el("books")) el("books").textContent = String(bookCount);
    if (el("chapters")) el("chapters").textContent = String(chapterCount);
    if (el("questions")) el("questions").textContent = String(questionCount);

    // Build chapter index
    chapterIndex = new Map();
    catalogData.forEach((book) => {
      book.chapters.forEach((ch) => chapterIndex.set(ch.chapter_id, ch));
    });
  } catch (error) {
    // Stat cards stay as "—"; books view will show error when opened
    console.error("Catalog load failed:", error.message);
  }
}

// ─── 6. Book / Chapter Selection View ────────────────────────────────────────
let selectedBookSlug = null;
let selectedChapterId = null;

// Per-chapter slider state  chapterId -> { value, max }
const sliderState = new Map();

function renderBooksView() {
  const grid = document.querySelector("[data-books-grid]");
  const panel = document.querySelector("[data-chapters-panel]");
  if (!grid || !panel) return;

  if (!catalogData) {
    // Show skeletons while loading
    const skeleton = `
      <div class="skeleton-book">
        <div class="skeleton skeleton-line--title"></div>
        <div class="skeleton skeleton-line"></div>
        <div class="skeleton skeleton-chapter"></div>
        <div class="skeleton skeleton-chapter"></div>
      </div>
    `;
    grid.innerHTML = skeleton + skeleton;
    panel.innerHTML = '<div class="chapters-placeholder"><p>Lade Buecher…</p></div>';
    return;
  }

  if (catalogData.length === 0) {
    grid.innerHTML = '<div class="state-card"><p>Es sind noch keine quizfaehigen Inhalte verfuegbar.</p></div>';
    panel.innerHTML = '<div class="chapters-placeholder"><p>Keine Buecher vorhanden.</p></div>';
    return;
  }

  // Render book tiles
  grid.innerHTML = catalogData.map((book) => `
    <button
      class="book-tile${selectedBookSlug === book.book_slug ? " is-active" : ""}"
      type="button"
      data-book-slug="${escapeHtml(book.book_slug)}"
    >
      <span class="book-tile__title">${escapeHtml(book.book_title)}</span>
      <span class="book-tile__meta">
        <span class="chip">${book.available_chapter_count} Kapitel</span>
        <span class="chip">${book.available_question_count} Fragen</span>
      </span>
    </button>
  `).join("");

  // Tile click handler
  grid.querySelectorAll(".book-tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      selectedBookSlug = tile.dataset.bookSlug;
      // Update active state
      grid.querySelectorAll(".book-tile").forEach((t) =>
        t.classList.toggle("is-active", t.dataset.bookSlug === selectedBookSlug)
      );
      const book = catalogData.find((b) => b.book_slug === selectedBookSlug);
      if (book) renderChaptersPanel(book, panel);
    });
  });

  // Restore or reset chapter panel
  const activeBook = selectedBookSlug
    ? catalogData.find((b) => b.book_slug === selectedBookSlug)
    : null;

  if (activeBook) {
    renderChaptersPanel(activeBook, panel);
  } else {
    panel.innerHTML = '<div class="chapters-placeholder"><p>Waehle links ein Buch aus, um die Kapitel zu sehen.</p></div>';
  }
}

function renderChaptersPanel(book, panel) {
  panel.innerHTML = book.chapters.map((ch) => `
    <div
      class="chapter-card${selectedChapterId === ch.chapter_id ? " is-selected" : ""}"
      data-chapter-id="${escapeHtml(ch.chapter_id)}"
    >
      <div class="chapter-card__title">${escapeHtml(ch.chapter_title)}</div>
      <div class="chapter-card__meta">${ch.available_question_count} Fragen · Stand ${escapeHtml(ch.source_version)}</div>
      <div class="chapter-card__summary">${escapeHtml(ch.summary || "Noch keine Zusammenfassung hinterlegt.")}</div>
    </div>
  `).join("");

  panel.querySelectorAll(".chapter-card").forEach((card) => {
    card.addEventListener("click", () => {
      selectedChapterId = card.dataset.chapterId;
      // Update selected state
      panel.querySelectorAll(".chapter-card").forEach((c) =>
        c.classList.toggle("is-selected", c.dataset.chapterId === selectedChapterId)
      );
      const chapter = chapterIndex.get(selectedChapterId);
      if (chapter) renderStartPanel(chapter, panel);
    });
  });

  // If a chapter was already selected in this book, show its start panel
  if (selectedChapterId) {
    const ch = book.chapters.find((c) => c.chapter_id === selectedChapterId);
    if (ch) renderStartPanel(ch, panel);
  }
}

function renderStartPanel(chapter, panel) {
  // Restore or compute initial slider value
  const saved = sliderState.get(chapter.chapter_id);
  const sliderMax = Math.max(chapter.available_question_count, 1);
  const sliderVal = saved?.value ?? Math.min(10, sliderMax);

  // Replace only the chapter card that is selected, leaving others intact,
  // by appending the start panel after the chapter list.
  const existing = panel.querySelector(".start-panel");
  if (existing) existing.remove();

  const startPanelHtml = `
    <div class="start-panel" data-start-panel>
      <div class="start-panel__title">${escapeHtml(chapter.chapter_title)}</div>
      <div class="field">
        <label for="range-questions">Anzahl Fragen: <span data-range-label>${sliderVal}</span></label>
        <div class="range-wrapper">
          <input
            id="range-questions"
            type="range"
            min="1"
            max="${sliderMax}"
            value="${sliderVal}"
            data-question-range
          >
          <div class="range-bubble" data-range-bubble>${sliderVal}</div>
        </div>
      </div>
      <button class="btn btn--primary btn--large" type="button" data-start-quiz>Quiz starten</button>
      <div class="error-message" data-start-error></div>
    </div>
  `;
  panel.insertAdjacentHTML("beforeend", startPanelHtml);

  // Wire up slider
  const rangeInput = panel.querySelector("[data-question-range]");
  const rangeBubble = panel.querySelector("[data-range-bubble]");
  const rangeLabel = panel.querySelector("[data-range-label]");

  function updateRangeVisuals() {
    const val = Number(rangeInput.value);
    const min = Number(rangeInput.min);
    const max = Number(rangeInput.max);
    const pct = ((val - min) / (max - min)) * 100;
    rangeInput.style.background =
      `linear-gradient(to right, var(--clay) 0%, var(--clay) ${pct}%, var(--mist) ${pct}%, var(--mist) 100%)`;
    if (rangeBubble) {
      rangeBubble.textContent = val;
      rangeBubble.style.left = `calc(${pct}% + ${(0.5 - pct / 100) * 22}px)`;
    }
    if (rangeLabel) rangeLabel.textContent = val;
    sliderState.set(chapter.chapter_id, { value: val, max: sliderMax });
  }

  rangeInput.addEventListener("input", updateRangeVisuals);
  requestAnimationFrame(updateRangeVisuals);

  // Wire up start button
  panel.querySelector("[data-start-quiz]").addEventListener("click", async () => {
    const errorEl = panel.querySelector("[data-start-error]");
    if (errorEl) errorEl.textContent = "";
    try {
      await startQuiz(chapter.chapter_id, Number(rangeInput.value));
    } catch (err) {
      if (errorEl) errorEl.textContent = err.message;
    }
  });
}

// ─── 7. Quiz State ────────────────────────────────────────────────────────────
let quizState = {
  quizId: null,
  items: [],
  currentIndex: 0,
  answers: {},
  results: null,
  chapter: null, // chapter metadata from API response
};

let activeKeyHandler = null;

// ─── 8. Start Quiz ────────────────────────────────────────────────────────────
async function startQuiz(chapterId, questionCount) {
  const response = await fetch("/api/v1/quizzes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chapter_id: chapterId, question_count: questionCount }),
  });

  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.detail || "Quiz konnte nicht gestartet werden.");
  }

  quizState = {
    quizId: payload.quiz_id,
    items: payload.items,
    currentIndex: 0,
    answers: {},
    results: null,
    chapter: payload.chapter,
  };

  navigateTo("view-quiz");
  renderQuizHeader(payload.chapter);
  showQuestion(0);
}

// ─── 9. Quiz Rendering ────────────────────────────────────────────────────────
function renderQuizHeader(chapter) {
  const header = document.querySelector("[data-quiz-header]");
  if (!header) return;
  header.innerHTML = `
    <p class="quiz-meta">${escapeHtml(chapter.book_title)} · ${escapeHtml(chapter.chapter_title)}</p>
    <div class="quiz-progress" data-quiz-progress>
      <div class="progress-bar" data-progress-bar></div>
    </div>
    <p class="progress-text" data-progress-text>Frage 1 von ${quizState.items.length}</p>
  `;
}

function showQuestion(index) {
  if (activeKeyHandler) {
    document.removeEventListener("keydown", activeKeyHandler);
    activeKeyHandler = null;
  }

  quizState.currentIndex = index;
  const item = quizState.items[index];
  const container = document.querySelector("[data-question-container]");
  const progressBar = document.querySelector("[data-progress-bar]");
  const progressText = document.querySelector("[data-progress-text]");
  const navigation = document.querySelector("[data-quiz-navigation]");
  const errorMessage = document.querySelector("[data-error-message]");

  if (errorMessage) errorMessage.textContent = "";

  // Update progress
  const progressPercent = ((index + 1) / quizState.items.length) * 100;
  if (progressBar) progressBar.style.width = `${progressPercent}%`;
  if (progressText) progressText.textContent = `Frage ${index + 1} von ${quizState.items.length}`;

  // Render question
  const savedAnswer = quizState.answers[item.item_id];
  let answerInput = "";
  if (item.question_type === "multiple_choice_single") {
    answerInput = renderMultipleChoice(item, savedAnswer);
  } else if (item.question_type === "free_text") {
    answerInput = renderFreeText(item, savedAnswer);
  }

  container.innerHTML = `
    <div class="question-card" data-question-item="${escapeHtml(item.item_id)}">
      <p class="question-type-badge">${getQuestionTypeLabel(item.question_type)}</p>
      <h3 class="question-prompt">${escapeHtml(item.prompt)}</h3>
      <div class="answer-input">
        ${answerInput}
      </div>
    </div>
  `;

  // Trigger enter animation
  const questionCard = container.querySelector(".question-card");
  if (questionCard) {
    requestAnimationFrame(() => questionCard.classList.add("is-entering"));
  }

  // Answer event listeners
  if (item.question_type === "multiple_choice_single") {
    container.querySelectorAll('input[type="radio"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        quizState.answers[item.item_id] = { selected_option_id: e.target.value };
        // Update is-selected on labels
        container.querySelectorAll(".option-label").forEach((lbl) => {
          lbl.classList.toggle("is-selected", lbl.querySelector("input")?.value === e.target.value);
        });
      });
    });
  } else if (item.question_type === "free_text") {
    const textarea = container.querySelector("textarea");
    if (textarea) {
      textarea.addEventListener("input", (e) => {
        quizState.answers[item.item_id] = { free_text_answer: e.target.value };
      });
    }
  }

  // Render navigation
  const isFirst = index === 0;
  const isLast = index === quizState.items.length - 1;

  navigation.innerHTML = `
    <button class="btn btn--ghost" type="button" data-nav-prev ${isFirst ? "disabled" : ""}>
      Zurück
    </button>
    <button class="btn btn--primary" type="button" data-nav-next>
      ${isLast ? "Quiz abschliessen" : "Weiter"}
    </button>
  `;

  if (!isFirst) {
    navigation.querySelector("[data-nav-prev]").addEventListener("click", () => showQuestion(index - 1));
  }

  navigation.querySelector("[data-nav-next]").addEventListener("click", () => {
    if (isLast) {
      submitQuiz();
    } else {
      showQuestion(index + 1);
    }
  });

  // Keyboard handler
  activeKeyHandler = (e) => {
    if (e.target.tagName === "TEXTAREA") return;

    const key = e.key.toUpperCase();
    const keyMap = { A: 0, B: 1, C: 2, D: 3, 1: 0, 2: 1, 3: 2, 4: 3 };

    if (item.question_type === "multiple_choice_single" && key in keyMap) {
      const radios = container.querySelectorAll('input[type="radio"]');
      const radio = radios[keyMap[key]];
      if (radio) {
        radio.checked = true;
        radio.dispatchEvent(new Event("change", { bubbles: true }));
        container.querySelectorAll(".option-label").forEach((label, i) => {
          label.classList.toggle("is-selected", i === keyMap[key]);
        });
      }
    } else if (e.key === "Enter") {
      e.preventDefault();
      const nextBtn = document.querySelector("[data-nav-next]");
      if (nextBtn) nextBtn.click();
    } else if (e.key === "Backspace" || e.key === "ArrowLeft") {
      if (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT") return;
      const prevBtn = document.querySelector("[data-nav-prev]");
      if (prevBtn && !prevBtn.disabled) prevBtn.click();
    }
  };
  document.addEventListener("keydown", activeKeyHandler);
}

function renderMultipleChoice(item, savedAnswer) {
  const selectedOptionId = savedAnswer?.selected_option_id;
  return `
    <div class="options-list">
      ${item.options.map((opt) => `
        <label class="option-label ${selectedOptionId === opt.option_id ? "is-selected" : ""}">
          <input
            type="radio"
            name="${escapeHtml(item.item_id)}"
            value="${escapeHtml(opt.option_id)}"
            ${selectedOptionId === opt.option_id ? "checked" : ""}
          >
          <span class="option-key">${escapeHtml(opt.option_key)}</span>
          <span class="option-text">${escapeHtml(opt.option_text)}</span>
        </label>
      `).join("")}
    </div>
  `;
}

function renderFreeText(item, savedAnswer) {
  const savedText = savedAnswer?.free_text_answer || "";
  return `
    <textarea
      class="free-text-input"
      rows="4"
      placeholder="Deine Antwort..."
    >${escapeHtml(savedText)}</textarea>
  `;
}

function getQuestionTypeLabel(type) {
  switch (type) {
    case "multiple_choice_single": return "Multiple Choice";
    case "free_text": return "Freitext";
    default: return type;
  }
}

// ─── 10. Submit Quiz ──────────────────────────────────────────────────────────
async function submitQuiz() {
  const navigation = document.querySelector("[data-quiz-navigation]");
  const errorMessage = document.querySelector("[data-error-message]");

  // Validate all answered
  const unanswered = quizState.items.filter((item) => !quizState.answers[item.item_id]);
  if (unanswered.length > 0) {
    if (errorMessage) {
      errorMessage.innerHTML = `
        <p class="error-text">Bitte beantworte alle Fragen.
        Noch offen: Frage ${unanswered.map((i) => quizState.items.indexOf(i) + 1).join(", ")}</p>
      `;
    }
    return;
  }

  if (navigation) navigation.querySelectorAll("button").forEach((btn) => (btn.disabled = true));

  try {
    const answers = quizState.items.map((item) => {
      const answer = quizState.answers[item.item_id];
      return {
        item_id: item.item_id,
        question_id: item.question_id,
        ...(answer.selected_option_id && { selected_option_id: answer.selected_option_id }),
        ...(answer.free_text_answer && { free_text_answer: answer.free_text_answer }),
      };
    });

    const response = await fetch(`/api/v1/quizzes/${quizState.quizId}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers }),
    });

    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "Antworten konnten nicht abgegeben werden.");
    }

    quizState.results = payload;
    showResults(payload);
  } catch (error) {
    if (errorMessage) {
      errorMessage.innerHTML = `
        <p class="error-text"><strong>Fehler:</strong> ${escapeHtml(error.message)}</p>
        <button class="btn btn--primary" type="button" data-retry-submit>Erneut versuchen</button>
      `;
      errorMessage.querySelector("[data-retry-submit]")?.addEventListener("click", submitQuiz);
    }
    if (navigation) navigation.querySelectorAll("button").forEach((btn) => (btn.disabled = false));
  }
}

// ─── 11. Confetti ─────────────────────────────────────────────────────────────
function celebrate() {
  const canvas = document.createElement("canvas");
  canvas.style.cssText = "position:fixed;inset:0;z-index:9999;pointer-events:none;";
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  document.body.appendChild(canvas);
  const ctx = canvas.getContext("2d");

  const isDark = document.documentElement.dataset.theme === "dark";
  const colors = isDark
    ? ["#d4795a", "#e2b94a", "#4a9e64", "#e8dfd0"]
    : ["#b85c38", "#d5a63a", "#2d7d46", "#dce5dd"];

  const particles = Array.from({ length: 110 }, () => ({
    x: canvas.width * 0.5 + (Math.random() - 0.5) * canvas.width * 0.6,
    y: -10 - Math.random() * 40,
    vx: (Math.random() - 0.5) * 4,
    vy: Math.random() * 2 + 1,
    size: Math.random() * 6 + 4,
    color: colors[Math.floor(Math.random() * colors.length)],
    opacity: 1,
    rotation: Math.random() * Math.PI * 2,
    rotationSpeed: (Math.random() - 0.5) * 0.15,
  }));

  const gravity = 0.12;
  const startTime = performance.now();
  const duration = 3500;

  function frame(now) {
    const elapsed = now - startTime;
    if (elapsed > duration) {
      canvas.remove();
      return;
    }

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const fadeStart = duration * 0.6;
    const globalFade = elapsed > fadeStart ? 1 - (elapsed - fadeStart) / (duration - fadeStart) : 1;

    for (const p of particles) {
      p.vy += gravity;
      p.x += p.vx;
      p.y += p.vy;
      p.rotation += p.rotationSpeed;
      p.vx *= 0.99;

      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rotation);
      ctx.globalAlpha = p.opacity * globalFade;
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
      ctx.restore();
    }

    requestAnimationFrame(frame);
  }

  requestAnimationFrame(frame);
}

// ─── 12. Show Results ─────────────────────────────────────────────────────────
function showResults(results) {
  if (activeKeyHandler) {
    document.removeEventListener("keydown", activeKeyHandler);
    activeKeyHandler = null;
  }

  navigateTo("view-results");

  const percentage = Math.round((results.score_awarded / results.score_max) * 100);
  let scoreClass = "score-low";
  if (percentage >= 80) scoreClass = "score-high";
  else if (percentage >= 50) scoreClass = "score-medium";

  const itemResults = results.items.map((item) => {
    const originalItem = quizState.items.find((i) => i.item_id === item.item_id);
    return renderResultItem(item, originalItem);
  }).join("");

  const resultsRoot = document.querySelector("[data-results-root]");
  if (resultsRoot) {
    resultsRoot.innerHTML = `
      <div class="results-container">
        <div class="score-card ${scoreClass}">
          <p class="score-label">Dein Ergebnis</p>
          <p class="score-value">${results.score_awarded} / ${results.score_max}</p>
          <p class="score-percentage">${percentage}%</p>
        </div>
        <div class="results-details">
          <h4>Detailauswertung</h4>
          ${itemResults}
        </div>
      </div>
    `;
    // Trigger enter animation
    const resultsEl = resultsRoot.querySelector(".results-container");
    if (resultsEl) requestAnimationFrame(() => resultsEl.classList.add("is-entering"));
  }

  if (percentage >= 80) celebrate();

  // Save to history
  const chapter = chapterIndex.get(selectedChapterId);
  saveToHistory({
    chapter_title: chapter?.chapter_title || "Unbekannt",
    score_awarded: results.score_awarded,
    score_max: results.score_max,
    percentage,
    date: new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }),
  });
  renderHistory();

  // Render action buttons
  const actionsEl = document.querySelector("[data-results-actions]");
  if (actionsEl) {
    const wrongItems = quizState.items.filter((item) => {
      const r = results.items.find((ri) => ri.item_id === item.item_id);
      return r && !r.is_correct;
    });

    actionsEl.innerHTML = `
      <button class="btn btn--ghost" type="button" data-retry-wrong ${wrongItems.length === 0 ? "disabled" : ""}>
        ${wrongItems.length === 0 ? "Alles richtig!" : "Falsche wiederholen"}
      </button>
      <button class="btn btn--primary" type="button" data-restart-quiz>
        Neues Quiz starten
      </button>
      <button class="btn btn--ghost" type="button" data-action="go-landing">
        Zur Startseite
      </button>
    `;

    actionsEl.querySelector("[data-restart-quiz]")?.addEventListener("click", () => {
      navigateTo("view-select");
      renderBooksView();
    });

    if (wrongItems.length > 0) {
      actionsEl.querySelector("[data-retry-wrong]")?.addEventListener("click", () => {
        quizState.items = wrongItems;
        quizState.currentIndex = 0;
        quizState.answers = {};
        quizState.results = null;

        navigateTo("view-quiz");
        // Re-render header with updated count
        renderQuizHeader(quizState.chapter);
        const progressBar = document.querySelector("[data-progress-bar]");
        const progressText = document.querySelector("[data-progress-text]");
        if (progressBar) progressBar.style.width = "0%";
        if (progressText) progressText.textContent = `Frage 1 von ${wrongItems.length}`;
        showQuestion(0);
      });
    }
  }
}

function renderResultItem(result, originalItem) {
  const isCorrect = result.is_correct;
  const statusClass = isCorrect ? "is-correct" : "is-incorrect";
  const statusIcon = isCorrect ? "✓" : "✗";

  let correctAnswerInfo = "";
  if (!isCorrect && result.question_type === "multiple_choice_single") {
    correctAnswerInfo = `
      <p class="correct-answer">
        Richtige Antwort: <strong>${escapeHtml(result.correct_option_key)}</strong> –
        ${escapeHtml(result.correct_option_text || "")}
      </p>
    `;
  } else if (!isCorrect && result.question_type === "free_text" && result.accepted_answer_examples?.length) {
    correctAnswerInfo = `
      <p class="correct-answer">
        Mögliche Antworten: ${result.accepted_answer_examples.slice(0, 2).map((a) => escapeHtml(a)).join("; ")}
      </p>
    `;
  }

  return `
    <div class="result-item ${statusClass}">
      <div class="result-header">
        <span class="result-status">${statusIcon}</span>
        <span class="result-type">${getQuestionTypeLabel(result.question_type)}</span>
        <span class="result-points">${result.points_awarded}/${result.points_max} Punkte</span>
      </div>
      <p class="result-question">${escapeHtml(originalItem?.prompt || "")}</p>
      <p class="result-feedback">${escapeHtml(result.feedback)}</p>
      ${correctAnswerInfo}
    </div>
  `;
}

// ─── 13. App Init ─────────────────────────────────────────────────────────────
loadCatalog();
