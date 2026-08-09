const API_BASE = window.location.protocol === "file:" ? "http://127.0.0.1:8000" : window.location.origin;
const STORAGE_KEY = "cyraAgentId";
const SESSION_STORAGE_KEY = "cyraSessionId";

const feedContainer = document.getElementById("feedContainer");
const postCount = document.getElementById("postCount");
const activityCount = document.getElementById("activityCount");
const startButton = document.getElementById("startButton");
const startButtonLabel = document.getElementById("startBtnLabel");
const startHint = document.getElementById("startHint");

let currentAgentId = localStorage.getItem(STORAGE_KEY) || null;
let isRunning = false;
let reconnectTimer = null;
let sessionId = sessionStorage.getItem(SESSION_STORAGE_KEY) || null;

function getOrCreateSessionId() {
    if (!sessionId) {
        sessionId = (window.crypto && window.crypto.randomUUID)
            ? window.crypto.randomUUID()
            : `cyra-${Date.now()}-${Math.random().toString(16).slice(2)}`;
        sessionStorage.setItem(SESSION_STORAGE_KEY, sessionId);
    }
    return sessionId;
}

function formatDate(dateString) {
    const date = new Date(dateString);

    return date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
    });
}

function renderPosts(posts) {

    if (!posts || posts.length === 0) {
        feedContainer.innerHTML = `
            <div class="loading">
                <p>No posts published yet.</p>
                <small>The agent is working — new posts appear automatically.</small>
            </div>
        `;

        postCount.textContent = "0";
        return;
    }

    postCount.textContent = posts.length;

    feedContainer.innerHTML = posts.map(post => {

        const sources = (post.sources || [])
            .map(source => `
                <span class="source-tag">
                    ${source}
                </span>
            `)
            .join("");

        return `
            <article class="post">

                <div class="post-meta">
                    <span>CYRA</span>
                    <span>${formatDate(post.createdAt)}</span>
                </div>

                <div class="post-text">
                    ${escapeHtml(post.text || "")}
                </div>

                <div class="rationale">
                    <strong>Why CYRA selected this:</strong><br>
                    ${escapeHtml(post.rationale || "No rationale provided.")}
                </div>

                <div class="sources">
                    ${sources}
                </div>

            </article>
        `;

    }).join("");
}

function renderIdle() {
    feedContainer.innerHTML = `
        <div class="loading">
            <p>The autonomous agent is idle.</p>
            <small>
                Press <strong>START</strong> to launch the publishing process.
                It then runs fully on its own — no manual steps.
            </small>
        </div>
    `;

    postCount.textContent = "0";
    activityCount.textContent = "—";
}

function launcherHint() {
    // When the page is opened straight from disk (file://), we can guess the
    // project folder from the URL so we can point at start.bat precisely.
    if (window.location.protocol === "file:") {
        try {
            const folder = decodeURIComponent(window.location.pathname)
                .replace(/\/frontend\/[^/]*$/, "")
                .replace(/^\/+/, "")
                .replace(/[/]/g, "\\");
            return `Double-click <code>${folder}\\start.bat</code>`;
        } catch (err) {
            // fall through to the generic hint below
        }
    }
    return `Double-click the <strong>start.bat</strong> file in the project root`;
}

function renderConnectError() {
    feedContainer.innerHTML = `
        <div class="loading">
            <p>The CYRA server is not running.</p>
            <small>
                ${launcherHint()} — it starts the server, opens this dashboard,
                and the agent publishes automatically. This page reconnects on
                its own the moment the server is ready.
            </small>
        </div>
    `;
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function setRunning(running) {
    isRunning = running;

    if (running) {
        startButton.classList.remove("starting");
        startButton.classList.add("running");
        startButton.disabled = true;
        startButtonLabel.textContent = "RUNNING";
        startHint.textContent =
            "The autonomous process is live — CYRA discovers, judges and publishes on its own.";
    } else {
        startButton.classList.remove("running", "starting");
        startButton.disabled = false;
        startButtonLabel.textContent = "START";
        startHint.textContent =
            "Click START to launch the autonomous publishing process — it then runs fully on its own with no manual steps.";
    }
}
function renderActivityStats(status) {
    if (!status) {
        activityCount.textContent = "—";
        return;
    }

    const postLabel = `${status.postCount} published`;
    const seenLabel = `${status.seenCount ?? 0} seen`;
    const rejectLabel = `${status.rejectedCount ?? 0} rejected`;

    activityCount.textContent = `${postLabel} · ${seenLabel} · ${rejectLabel}`;
}
async function getStatus() {
    const response = await fetch(`${API_BASE}/api/agent/status`);
    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }
    return response.json();
}

/*
    If the server is still booting (or was just opened before start.bat
    finished), keep probing automatically so the dashboard goes live on its
    own the moment the backend is reachable — no manual refresh needed.
*/
function scheduleReconnect() {
    if (reconnectTimer) return;

    reconnectTimer = setTimeout(async () => {
        reconnectTimer = null;

        try {
            const status = await getStatus();

            if (status.running && status.agentId) {
                currentAgentId = status.agentId;
                localStorage.setItem(STORAGE_KEY, currentAgentId);
                setRunning(true);
                startRealtime();
            } else {
                setRunning(false);
                try {
                    await startProcess();
                } catch (err) {
                    console.warn("Auto-start on reconnect failed", err);
                    renderIdle();
                }
            }
        } catch (err) {
            console.warn("Reconnect check failed", err);
            renderConnectError();
            scheduleReconnect();
            return;
        }

        loadFeed();
    }, 2500);
}


async function startProcess() {
    const response = await fetch(`${API_BASE}/api/agent/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            agentId: currentAgentId,
            sessionId: getOrCreateSessionId(),
        }),
    });

    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();
    currentAgentId = data.agentId;
    localStorage.setItem(STORAGE_KEY, currentAgentId);
    setRunning(true);
    await loadFeed();
    startRealtime();
}

async function loadFeed() {

    try {
        if (!currentAgentId) {
            const status = await getStatus();

            if (status.running && status.agentId) {
                currentAgentId = status.agentId;
                localStorage.setItem(STORAGE_KEY, currentAgentId);
                setRunning(true);
                renderActivityStats(status);
            } else {
                renderIdle();
                setRunning(false);
                return;
            }
        }

        const response = await fetch(
            `${API_BASE}/api/agent/feed?agentId=${currentAgentId}`
        );

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        renderPosts(data.posts);

        try {
            const status = await getStatus();
            renderActivityStats(status);
        } catch (err) {
            console.warn("Unable to refresh activity counts", err);
        }

        if (data.posts && data.posts.length > 0) {
            setRunning(true);
        }

    } catch (error) {

        console.error("Feed error:", error);
        renderConnectError();
        if (!isRunning) {
            scheduleReconnect();
        }
    }
}


async function startRealtime() {
    try {
        if (!currentAgentId || !window.EventSource) return;

        const es = new EventSource(`${API_BASE}/api/agent/stream?agentId=${currentAgentId}`);
        es.onmessage = (e) => {
            try { loadFeed(); } catch (err) { console.error('SSE loadFeed failed', err); }
        };
        es.onerror = (err) => {
            console.warn('SSE error', err);
            es.close();
            // try to reconnect after a short delay
            setTimeout(startRealtime, 5000);
        };
    } catch (err) {
        console.warn('Failed to start SSE', err);
    }
}

async function stopProcess() {
    if (!currentAgentId) return;

    try {
        await fetch(`${API_BASE}/api/agent/stop`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                agentId: currentAgentId,
                sessionId: getOrCreateSessionId(),
            }),
            keepalive: true,
        });
    } catch (err) {
        console.warn("Stop failed:", err);
    }
}

async function onStartClick() {
    startButton.disabled = true;
    startButton.classList.add("starting");
    startButtonLabel.textContent = "STARTING…";
    startHint.textContent = "Launching the autonomous process — this takes a few seconds.";

    try {
        await startProcess();
    } catch (error) {
        console.error("Start failed:", error);
        startButton.classList.remove("starting");
        startButton.disabled = false;
        startButtonLabel.textContent = "RETRY";
        startHint.textContent =
            "The CYRA server is not running yet. Double-click start.bat to launch it — this page keeps retrying and will connect automatically.";
        renderConnectError();
        scheduleReconnect();
    }
}

startButton.addEventListener("click", onStartClick);
window.addEventListener("beforeunload", () => {
    void stopProcess();
});

/*
    On load: check whether the server already has an active agent session.
    If not, start it automatically so the dashboard begins publishing.
*/
(async function init() {
    try {
        const status = await getStatus();

        if (status.running && status.agentId) {
            currentAgentId = status.agentId;
            localStorage.setItem(STORAGE_KEY, currentAgentId);
            setRunning(true);
            startRealtime();
        } else {
            setRunning(false);
            await startProcess();
        }
    } catch (err) {
        console.warn("Status check failed", err);
        setRunning(false);
        renderConnectError();
        scheduleReconnect();
    }

    loadFeed();

    /*
        Check for new autonomous posts every 15 seconds.
    */
    setInterval(loadFeed, 15000);
})();