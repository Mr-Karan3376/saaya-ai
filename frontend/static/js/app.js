let authToken = sessionStorage.getItem("saaya_token") || "";
let currentUser = null;
let selectedMood = "worried";
let resourcesCache = { coping_activities: [], study_lessons: [], helplines: [] };
let completedLessons = [];
let moodChart = null;
let breathTimer = null;
let lastEscTs = 0;

function esc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function speakGentle(text) {
  if (!("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 0.94;
    window.speechSynthesis.speak(u);
  } catch (_) {}
}

async function api(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (authToken) headers["Authorization"] = `Bearer ${authToken}`;
  const res = await fetch(url, { ...opts, headers });
  const txt = await res.text();
  let data = {};
  try { data = JSON.parse(txt); } catch (_) { data = { detail: txt }; }
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

/* ---------- Instant Quick Exit (Study Cover) ---------- */
function activateQuickExit() {
  document.getElementById("saaya-shell").style.display = "none";
  document.getElementById("cover-screen").classList.add("active");
  document.title = "Class 8 NCERT Science & Math Notes";
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}
document.getElementById("quick-exit-btn").addEventListener("click", activateQuickExit);
document.getElementById("return-saaya-btn").addEventListener("click", () => {
  document.getElementById("cover-screen").classList.remove("active");
  document.getElementById("saaya-shell").style.display = "block";
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    const now = Date.now();
    if (now - lastEscTs < 650) activateQuickExit();
    lastEscTs = now;
  }
});

/* ---------- Guide & Tabs ---------- */
document.getElementById("toggle-guide-btn").addEventListener("click", () => {
  const g = document.getElementById("guide-card");
  g.style.display = g.style.display === "none" ? "block" : "none";
});
document.getElementById("hide-guide-btn").addEventListener("click", () => {
  document.getElementById("guide-card").style.display = "none";
});

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "journal") loadJournals();
    if (btn.dataset.tab === "counselor") loadCounselorAlerts();
  });
});

document.querySelectorAll("#mood-row .mood-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    selectedMood = chip.dataset.mood;
    document.querySelectorAll("#mood-row .mood-chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
  });
});

/* ---------- Auth ---------- */
async function enterWorkspace(user) {
  currentUser = user;
  document.getElementById("auth-section").style.display = "none";
  document.getElementById("app-workspace").style.display = "block";
  document.getElementById("logout-btn").style.display = "inline-block";
  document.getElementById("user-badge").textContent = `${user.display_name} (${user.role})`;
  document.getElementById("counselor-tab-btn").style.display = user.role === "counselor" ? "inline-block" : "none";

  resourcesCache = await api("/api/resources");
  renderCoping(resourcesCache.coping_activities);
  renderHelplines(resourcesCache.helplines);
  const prog = await api("/api/study/progress");
  completedLessons = prog.completed_lessons || [];
  renderStudyLessons(resourcesCache.study_lessons);
  await loadCheckins();
  await loadJournals();
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("login-err");
  errEl.style.display = "none";
  try {
    const res = await api("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("login-user").value,
        password: document.getElementById("login-pass").value,
      }),
    });
    authToken = res.token;
    sessionStorage.setItem("saaya_token", authToken);
    await enterWorkspace(res.user);
  } catch (err) {
    errEl.textContent = err.message;
    errEl.style.display = "block";
  }
});

document.getElementById("reg-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("reg-err");
  errEl.style.display = "none";
  try {
    const res = await api("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        display_name: document.getElementById("reg-name").value,
        username: document.getElementById("reg-user").value,
        grade_band: document.getElementById("reg-grade").value,
        password: document.getElementById("reg-pass").value,
      }),
    });
    authToken = res.token;
    sessionStorage.setItem("saaya_token", authToken);
    await enterWorkspace(res.user);
  } catch (err) {
    errEl.textContent = err.message;
    errEl.style.display = "block";
  }
});

document.getElementById("logout-btn").addEventListener("click", () => {
  authToken = "";
  currentUser = null;
  sessionStorage.removeItem("saaya_token");
  document.getElementById("app-workspace").style.display = "none";
  document.getElementById("auth-section").style.display = "grid";
  document.getElementById("logout-btn").style.display = "none";
  document.getElementById("user-badge").textContent = "";
});

/* ---------- Voice Input (Web Speech API) ---------- */
document.getElementById("voice-in-btn").addEventListener("click", () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    alert("Voice input is not supported in this browser (works best in Chrome/Edge). You can type freely instead.");
    return;
  }
  const rec = new SR();
  rec.lang = "en-IN";
  rec.onresult = (ev) => {
    const spoken = ev.results[0][0].transcript;
    const box = document.getElementById("ci-text");
    box.value = (box.value ? box.value + " " : "") + spoken;
  };
  rec.onerror = () => alert("Microphone permission denied or unavailable. Please type your check-in.");
  rec.start();
});

/* ---------- Emotional Check-In & Chart ---------- */
document.getElementById("checkin-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("ci-err");
  const btn = document.getElementById("ci-btn");
  errEl.style.display = "none";
  btn.disabled = true;
  try {
    const res = await api("/api/checkin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mood: selectedMood,
        intensity: parseInt(document.getElementById("ci-intensity").value, 10),
        text: document.getElementById("ci-text").value,
      }),
    });
    const a = res.analysis;
    const cls = a.risk_level === "CRITICAL" ? "banner-danger" : a.risk_level === "ELEVATED" ? "banner-warn" : "banner-ok";
    const copingHtml = a.recommended_coping.map((c) => `<li><strong>${esc(c.title)}</strong> (${esc(c.duration)})</li>`).join("");
    const eduHtml = a.recommended_lessons.map((l) => `<li><strong>${esc(l.title)}</strong> — ${esc(l.subject)}</li>`).join("");

    document.getElementById("ci-response").innerHTML = `
      <div class="banner ${cls}">
        <strong>Detected State: ${esc(a.emotion_label)}</strong> (Risk: ${esc(a.risk_level)})<br/>
        ${esc(a.support_message)}
        <div style="margin-top:8px;"><button type="button" class="btn btn-secondary btn-sm" id="speak-support-btn">🔊 Read Gently</button></div>
      </div>
      <div class="item-card">
        <strong>Recommended Coping Steps:</strong>
        <ul style="padding-left:18px; margin-top:4px; font-size:0.86rem;">${copingHtml}</ul>
        <strong style="display:block; margin-top:8px;">Recommended 5-Min Study Picks:</strong>
        <ul style="padding-left:18px; margin-top:4px; font-size:0.86rem;">${eduHtml}</ul>
      </div>
    `;
    document.getElementById("speak-support-btn").addEventListener("click", () => speakGentle(a.support_message));
    document.getElementById("ci-text").value = "";
    await loadCheckins();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.style.display = "block";
  } finally {
    btn.disabled = false;
  }
});

async function loadCheckins() {
  const data = await api("/api/checkins");
  if (typeof Chart === "undefined") return;
  const ctx = document.getElementById("mood-chart")?.getContext("2d");
  if (!ctx) return;
  if (moodChart) moodChart.destroy();
  moodChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: data.checkins.map((_, i) => `Check-In #${i + 1}`),
      datasets: [{
        label: "Emotional Intensity (1=Calm, 5=Strong)",
        data: data.checkins.map((c) => c.intensity),
        borderColor: "#0f766e",
        backgroundColor: "rgba(15, 118, 110, 0.14)",
        fill: true,
        tension: 0.25,
      }],
    },
    options: { responsive: true, maintainAspectRatio: false, scales: { y: { min: 1, max: 5, ticks: { stepSize: 1 } } } },
  });
}

/* ---------- Encrypted Journal ---------- */
async function loadJournals() {
  const data = await api("/api/journals");
  const el = document.getElementById("journal-list");
  if (!data.journals.length) {
    el.innerHTML = `<p style="color:var(--muted);">No private entries yet. Your entries are encrypted before storage.</p>`;
    return;
  }
  el.innerHTML = data.journals
    .map(
      (j) => `
      <div class="item-card">
        <div class="card-head" style="margin-bottom:4px;">
          <strong>🔐 ${esc(j.title)}</strong>
          <button class="btn btn-secondary btn-sm" data-del-j="${j.id}">Delete</button>
        </div>
        <div style="font-size:0.78rem; color:var(--muted); margin-bottom:6px;">Mood: ${esc(j.mood_tag)} • Fernet AES Encrypted</div>
        <div style="font-size:0.9rem; white-space:pre-wrap;">${esc(j.body)}</div>
      </div>`
    )
    .join("");

  el.querySelectorAll("[data-del-j]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Delete this private journal entry permanently?")) return;
      await api(`/api/journals/${btn.dataset.delJ}`, { method: "DELETE" });
      loadJournals();
    });
  });
}

document.getElementById("journal-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await api("/api/journals", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: document.getElementById("j-title").value,
      mood_tag: document.getElementById("j-mood").value,
      body: document.getElementById("j-body").value,
    }),
  });
  document.getElementById("j-title").value = "";
  document.getElementById("j-body").value = "";
  loadJournals();
});

/* ---------- Coping & Breathing Timer ---------- */
const BREATH_PHASES = [
  { label: "Inhale (4s)", expand: true },
  { label: "Hold (4s)", expand: true },
  { label: "Exhale (4s)", expand: false },
  { label: "Rest (4s)", expand: false },
];
let phaseIdx = 0;

document.getElementById("start-breath-btn").addEventListener("click", () => {
  if (breathTimer) clearInterval(breathTimer);
  const circle = document.getElementById("breath-circle");
  const step = () => {
    const p = BREATH_PHASES[phaseIdx % 4];
    circle.textContent = p.label;
    circle.classList.toggle("expand", p.expand);
    phaseIdx++;
  };
  step();
  breathTimer = setInterval(step, 4000);
});

document.getElementById("stop-breath-btn").addEventListener("click", () => {
  if (breathTimer) clearInterval(breathTimer);
  breathTimer = null;
  const circle = document.getElementById("breath-circle");
  circle.textContent = "Ready";
  circle.classList.remove("expand");
});

function renderCoping(items) {
  document.getElementById("coping-list").innerHTML = items
    .map(
      (c) => `
      <div class="item-card">
        <strong>${esc(c.title)}</strong> <span style="font-size:0.8rem; color:var(--muted);">(${esc(c.duration)})</span>
        <ol style="padding-left:18px; margin-top:6px; font-size:0.87rem;">
          ${c.steps.map((s) => `<li>${esc(s)}</li>`).join("")}
        </ol>
      </div>`
    )
    .join("");
}

/* ---------- Study Recovery Hub ---------- */
function renderStudyLessons(lessons) {
  document.getElementById("study-progress-badge").textContent = `${completedLessons.length} / ${lessons.length} Completed`;
  const el = document.getElementById("study-list");
  el.innerHTML = lessons
    .map((l) => {
      const done = completedLessons.includes(l.id);
      return `
      <div class="item-card" style="border-left-color:${done ? "#15803d" : "#4f46e5"};">
        <div class="card-head" style="margin-bottom:4px;">
          <strong>${done ? "✅ " : ""}${esc(l.title)}</strong>
          <span style="font-size:0.8rem; color:var(--muted);">${esc(l.subject)} • ${esc(l.grade_band)}</span>
        </div>
        <p style="font-size:0.88rem; margin-bottom:6px;">${esc(l.summary)}</p>
        <ul style="padding-left:18px; font-size:0.85rem; margin-bottom:10px;">
          ${l.key_points.map((k) => `<li>${esc(k)}</li>`).join("")}
        </ul>
        <div style="font-size:0.86rem; font-weight:700; margin-bottom:6px;">Quick Check: ${esc(l.quick_check.question)}</div>
        <div class="btn-row">
          ${l.quick_check.options
            .map((opt, oi) => `<button class="btn btn-secondary btn-sm" data-lesson="${l.id}" data-right="${oi === l.quick_check.correct_index ? "1" : "0"}">${esc(opt)}</button>`)
            .join("")}
        </div>
      </div>`;
    })
    .join("");

  el.querySelectorAll("[data-lesson]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const isRight = btn.dataset.right === "1";
      if (!isRight) {
        alert("Almost! Review the 3 bullet points above and try another option.");
        return;
      }
      const res = await api("/api/study/complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lesson_id: btn.dataset.lesson, quiz_correct: true }),
      });
      completedLessons = res.completed_lessons || [];
      renderStudyLessons(lessons);
    });
  });
}

/* ---------- Helplines, Silent Help & Counselor Queue ---------- */
function renderHelplines(items) {
  document.getElementById("helpline-grid").innerHTML = items
    .map(
      (h) => `
      <div class="helpline-card">
        <div class="helpline-num">📞 ${esc(h.number)}</div>
        <strong>${esc(h.name)}</strong>
        <div style="font-size:0.78rem; color:var(--muted);">${esc(h.hours)}</div>
        <p style="font-size:0.83rem; margin-top:4px;">${esc(h.purpose)}</p>
      </div>`
    )
    .join("");
}

document.getElementById("help-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const res = await api("/api/help/silent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      urgency: document.getElementById("h-urgency").value,
      safe_contact_hint: document.getElementById("h-contact").value,
      message: document.getElementById("h-msg").value,
    }),
  });
  const st = document.getElementById("help-status");
  st.textContent = `Encrypted Silent Help Request #${res.request_id} (${res.urgency}) safely logged for a school counselor.`;
  st.style.display = "block";
  document.getElementById("h-msg").value = "";
});

async function loadCounselorAlerts() {
  const el = document.getElementById("counselor-list");
  try {
    const data = await api("/api/counselor/alerts");
    if (!data.alerts.length) {
      el.innerHTML = `<p style="color:var(--muted);">No silent help requests in queue.</p>`;
      return;
    }
    el.innerHTML = data.alerts
      .map(
        (a) => `
        <div class="item-card" style="border-left-color:${a.resolved ? "#15803d" : "#b91c1c"};">
          <div class="card-head" style="margin-bottom:4px;">
            <strong>#${a.id} • ${esc(a.student_alias)} (${esc(a.urgency)})</strong>
            ${a.resolved ? `<span style="color:#15803d; font-weight:700;">✅ Resolved</span>` : `<button class="btn btn-primary btn-sm" data-res-a="${a.id}">Mark Resolved</button>`}
          </div>
          <div style="font-size:0.8rem; color:var(--muted); margin-bottom:4px;">Contact Hint: ${esc(a.safe_contact_hint)}</div>
          <div style="font-size:0.9rem;">${esc(a.message)}</div>
        </div>`
      )
      .join("");
    el.querySelectorAll("[data-res-a]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api(`/api/counselor/alerts/${btn.dataset.resA}/resolve`, { method: "POST" });
        loadCounselorAlerts();
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="banner banner-danger">${esc(err.message)}</div>`;
  }
}
document.getElementById("refresh-alerts-btn").addEventListener("click", loadCounselorAlerts);

/* ---------- Boot ---------- */
document.addEventListener("DOMContentLoaded", async () => {
  if (authToken) {
    try {
      const me = await api("/api/auth/me");
      await enterWorkspace(me.user);
    } catch (_) {
      authToken = "";
      sessionStorage.removeItem("saaya_token");
    }
  }
});
