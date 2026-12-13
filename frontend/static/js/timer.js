// Study timer + optional AI focus-monitor integration.
const SESSIONS_API_URL = "/sessions";
const MONITOR_API_URL = "/monitor";

let seconds = 0;
let intervalId = null;
let lastFailedPayload = null;
let monitoringRequested = false;
let monitoringAvailable = false;
let monitoringPollId = null;
let monitoringStartPromise = null;

const display = document.getElementById("timer-display");
const sessionDurationEl = document.getElementById("session-duration");
const status = document.getElementById("timer-status");
const subjectSelect = document.getElementById("subject-select");
const startBtn = document.getElementById("start-btn");
const pauseBtn = document.getElementById("pause-btn");
const resumeBtn = document.getElementById("resume-btn");
const stopBtn = document.getElementById("stop-btn");
const liveWaveform = document.getElementById("live-waveform");
const livePill = document.getElementById("live-pill");
const saveStatus = document.getElementById("save-status");
const retrySaveBtn = document.getElementById("retry-save-btn");

const monitoringToggle = document.getElementById("monitoring-toggle");
const monitorStatusEl = document.getElementById("monitor-status");
const cameraStatusEl = document.getElementById("monitor-camera-status");
const webcamPreview = document.getElementById("webcam-preview");
const webcamPreviewWrap = document.getElementById("webcam-preview-wrap");
const monitorFaceEl = document.getElementById("monitor-face");
const monitorEmotionEl = document.getElementById("monitor-emotion");
const monitorFocusStateEl = document.getElementById("monitor-focus-state");
const monitorFocusScoreEl = document.getElementById("monitor-focus-score");
const monitorDistractionsEl = document.getElementById("monitor-distractions");
const monitorDistractionTimeEl = document.getElementById("monitor-distraction-time");

function formatClock(value) {
  const h = String(Math.floor(value / 3600)).padStart(2, "0");
  const m = String(Math.floor((value % 3600) / 60)).padStart(2, "0");
  const sec = String(value % 60).padStart(2, "0");
  return `${h}:${m}:${sec}`;
}

function updateDisplays() {
  display.textContent = formatClock(seconds);
  sessionDurationEl.textContent = `${Math.floor(seconds / 60)} min`;
}

function tick() {
  seconds++;
  updateDisplays();
}

function showButtons({ start = false, pause = false, resume = false, stop = false }) {
  startBtn.classList.toggle("hidden", !start);
  pauseBtn.classList.toggle("hidden", !pause);
  resumeBtn.classList.toggle("hidden", !resume);
  stopBtn.classList.toggle("hidden", !stop);
}

async function saveSession(payload) {
  try {
    const response = await fetch(SESSIONS_API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (response.ok) return { ok: true, message: "Saved to your study log." };
    if (response.status >= 400 && response.status < 500) {
      return { ok: false, message: "The server rejected this session's data. It wasn't saved." };
    }
    return { ok: false, message: "The server had a problem saving this session. Try again shortly." };
  } catch (error) {
    console.error("Failed to save session:", error);
    return { ok: false, message: "Couldn't reach the server. Check your connection and try again." };
  }
}

function renderMonitoringStatus(data = {}) {
  monitoringAvailable = Boolean(data.camera_available);
  monitorStatusEl.textContent = data.error || (data.is_running
    ? "Monitoring: Active"
    : monitoringRequested
      ? "Monitoring: Inactive"
      : "Monitoring is inactive.");
  cameraStatusEl.textContent = data.error ? "Camera: unavailable" :
    (data.is_running && monitoringAvailable ? "Camera: connected" :
      (monitoringRequested && data.camera_available ? "Camera: stopped" : "Camera: off"));

  monitorFaceEl.textContent = data.face_detected === undefined ? "Not detected" : (data.face_detected ? "Detected" : "Not detected");
  monitorEmotionEl.textContent = data.emotion && data.emotion !== "unknown" ? data.emotion : "—";
  const stateLabels = { focused: "Focused", distracted: "Distracted", no_face: "No Face", unknown: "No Face" };
  monitorFocusStateEl.textContent = stateLabels[data.focus_state] || "No Face";
  monitorFocusScoreEl.textContent = data.focus_score === undefined ? "—" : `${Math.round(data.focus_score)} / 100`;
  monitorDistractionsEl.textContent = data.distraction_count ?? "0";
  monitorDistractionTimeEl.textContent = data.total_distraction_time === undefined
    ? "0.0 s" : `${Number(data.total_distraction_time).toFixed(1)} s`;

  if (monitoringRequested && data.camera_available && webcamPreviewWrap.classList.contains("hidden")) {
    webcamPreview.src = `${MONITOR_API_URL}/preview`;
    webcamPreviewWrap.classList.remove("hidden");
  }
  if (!data.is_running && monitoringPollId !== null && monitoringRequested && data.error) {
    clearInterval(monitoringPollId);
    monitoringPollId = null;
  }
}

async function fetchMonitoringStatus() {
  try {
    const response = await fetch(`${MONITOR_API_URL}/status`, { cache: "no-store" });
    if (!response.ok) throw new Error(`Status request failed (${response.status})`);
    const data = await response.json();
    renderMonitoringStatus(data);
    if (monitoringRequested && data.is_running === false && data.error) {
      monitorStatusEl.textContent = data.error;
    }
    return data;
  } catch (error) {
    console.error("Monitoring status error:", error);
    monitorStatusEl.textContent = "Could not retrieve monitoring status.";
    return null;
  }
}

async function startMonitoring() {
  monitoringRequested = true;
  monitoringAvailable = false;
  monitorStatusEl.textContent = "Starting webcam monitor…";
  cameraStatusEl.textContent = "Camera: starting";
  try {
    const response = await fetch(`${MONITOR_API_URL}/start`, { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Could not start monitoring.");
    if (result.status) renderMonitoringStatus(result.status);
    monitoringPollId = setInterval(fetchMonitoringStatus, 1000);
    await fetchMonitoringStatus();
  } catch (error) {
    console.error("Could not start AI monitoring:", error);
    monitorStatusEl.textContent = `Monitoring unavailable: ${error.message}`;
    cameraStatusEl.textContent = "Camera: unavailable";
    monitoringAvailable = false;
  }
}

async function stopMonitoring() {
  if (!monitoringRequested) return null;
  if (monitoringStartPromise) await monitoringStartPromise;

  if (monitoringPollId !== null) {
    clearInterval(monitoringPollId);
    monitoringPollId = null;
  }

  let finalStatus = null;
  try {
    const response = await fetch(`${MONITOR_API_URL}/stop`, { method: "POST" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Could not stop monitoring.");
    finalStatus = result.status || null;
  } catch (error) {
    console.error("Could not stop AI monitoring:", error);
    monitorStatusEl.textContent = `Monitor stop warning: ${error.message}`;
  }

  // Read once more after stop so the saved payload uses the final counters.
  try {
    const response = await fetch(`${MONITOR_API_URL}/status`, { cache: "no-store" });
    if (response.ok) finalStatus = await response.json();
  } catch (error) {
    console.warn("Could not retrieve final monitor metrics:", error);
  }

  webcamPreview.removeAttribute("src");
  webcamPreviewWrap.classList.add("hidden");
  renderMonitoringStatus({ ...(finalStatus || {}), is_running: false });
  return finalStatus;
}

function resetMonitoringDisplay() {
  monitoringRequested = false;
  monitoringAvailable = false;
  if (monitoringPollId !== null) clearInterval(monitoringPollId);
  monitoringPollId = null;
  webcamPreview.removeAttribute("src");
  webcamPreviewWrap.classList.add("hidden");
  monitorStatusEl.textContent = "Monitoring is inactive.";
  cameraStatusEl.textContent = "Camera: off";
  monitorFaceEl.textContent = "—";
  monitorEmotionEl.textContent = "—";
  monitorFocusStateEl.textContent = "—";
  monitorFocusScoreEl.textContent = "—";
  monitorDistractionsEl.textContent = "—";
  monitorDistractionTimeEl.textContent = "—";
}

function start() {
  seconds = 0;
  lastFailedPayload = null;
  updateDisplays();
  saveStatus.classList.add("hidden");
  retrySaveBtn.classList.add("hidden");

  resetMonitoringDisplay();
  monitoringToggle.disabled = true;
  monitoringRequested = monitoringToggle.checked;
  monitoringAvailable = false;
  if (monitoringRequested) {
    monitoringStartPromise = startMonitoring();
  } else {
    resetMonitoringDisplay();
  }

  intervalId = setInterval(tick, 1000);
  status.textContent = "Session in progress";
  showButtons({ pause: true, stop: true });
  subjectSelect.disabled = true;
  liveWaveform.classList.remove("hidden");
  livePill?.classList.remove("hidden");
  livePill?.classList.add("flex");
}

function pause() {
  clearInterval(intervalId);
  status.textContent = "Paused";
  showButtons({ resume: true, stop: true });
  liveWaveform.classList.add("hidden");
}

function resume() {
  intervalId = setInterval(tick, 1000);
  status.textContent = "Session in progress";
  showButtons({ pause: true, stop: true });
  liveWaveform.classList.remove("hidden");
}

async function stop() {
  clearInterval(intervalId);
  showButtons({ start: true });
  subjectSelect.disabled = false;
  monitoringToggle.disabled = false;
  liveWaveform.classList.add("hidden");
  livePill?.classList.add("hidden");
  livePill?.classList.remove("flex");

  status.textContent = "Stopping monitor and saving session…";
  saveStatus.classList.remove("hidden");
  saveStatus.textContent = "Collecting final monitoring metrics…";
  retrySaveBtn.classList.add("hidden");

  let finalMetrics = null;
  if (monitoringRequested) {
    finalMetrics = await stopMonitoring();
  }

  const payload = {
    duration: Math.round(seconds / 60),
    // Keep the legacy field populated with the AI count so older consumers remain compatible.
    distractions: monitoringRequested ? (finalMetrics?.distraction_count ?? 0) : 0,
    // SessionCreate expects an integer for the legacy focus_score field.
    // Preserve the precise monitoring value separately in monitor_focus_score.
    focus_score: Math.round(finalMetrics?.focus_score ?? 0),
    monitoring_enabled: monitoringRequested,
    monitoring_available: Boolean(finalMetrics?.camera_available || monitoringAvailable),
    face_detected: finalMetrics?.face_detected ?? null,
    emotion: finalMetrics?.emotion ?? null,
    focus_state: finalMetrics?.focus_state ?? null,
    monitor_focus_score: finalMetrics?.focus_score ?? null,
    monitor_distraction_count: finalMetrics?.distraction_count ?? null,
    total_distraction_time: finalMetrics?.total_distraction_time ?? null,
    total_monitored_time: finalMetrics?.total_monitored_time ?? null,
  };

  saveStatus.textContent = "Saving to your study log…";
  const result = await saveSession(payload);
  saveStatus.textContent = result.message;

  if (result.ok) {
    status.textContent = "Session saved — nice work.";
    lastFailedPayload = null;
  } else {
    status.textContent = "Session ended";
    lastFailedPayload = payload;
    retrySaveBtn.classList.remove("hidden");
  }

  seconds = 0;
  updateDisplays();
  monitoringStartPromise = null;
  // Keep the final metrics visible after stopping; reset them when the next
  // session starts with monitoring disabled or explicitly reset by the user.
  monitoringRequested = false;
}

async function retrySave() {
  if (!lastFailedPayload) return;
  retrySaveBtn.classList.add("hidden");
  saveStatus.textContent = "Retrying…";
  const result = await saveSession(lastFailedPayload);
  saveStatus.textContent = result.message;
  if (result.ok) lastFailedPayload = null;
  else retrySaveBtn.classList.remove("hidden");
}

startBtn.addEventListener("click", start);
pauseBtn.addEventListener("click", pause);
resumeBtn.addEventListener("click", resume);
stopBtn.addEventListener("click", stop);
retrySaveBtn.addEventListener("click", retrySave);

updateDisplays();
