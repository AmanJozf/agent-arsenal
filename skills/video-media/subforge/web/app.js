(() => {
  const state = {
    videos: [],
    models: [],
    config: {},
    filter: "all",
    search: "",
    activeVideo: null,
    activeSrtPath: null,
    activeMuxVideoPath: null,
    pollTimer: null,
    seenDoneJobs: new Set(),
    hiddenJobs: new Set(),
  };

  const $ = (id) => document.getElementById(id);

  function fmtDuration(seconds) {
    if (!seconds || seconds <= 0) return "—";
    const total = Math.floor(seconds);
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h > 0) return `${h}h ${String(m).padStart(2, "0")}m`;
    return `${m}m ${String(s).padStart(2, "0")}s`;
  }

  function fmtClock(seconds) {
    const total = Math.max(0, Math.floor(seconds || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return h > 0
      ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
      : `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function fmtSize(bytes) {
    if (!bytes) return "";
    const gb = bytes / (1024 * 1024 * 1024);
    if (gb >= 1) return `${gb.toFixed(2)} GB`;
    return `${(bytes / (1024 * 1024)).toFixed(0)} MB`;
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  let toastTimer = null;
  function showToast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.style.borderColor = isError ? "var(--missing)" : "var(--accent)";
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 3400);
  }

  async function api(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || `Request failed (${res.status})`);
    }
    return data;
  }

  function statusBadge(status, hasPgs) {
    if (status === "ready") return `<span class="badge badge-ready">Ready (.srt)</span>`;
    if (status === "embedded_text") return `<span class="badge badge-embedded_text">Embedded Text</span>`;
    if (status === "embedded_image") return `<span class="badge badge-embedded_image">PGS (Image)</span>`;
    return `<span class="badge badge-missing">${hasPgs ? "PGS Only" : "Missing"}</span>`;
  }

  function openModal(id) {
    $(id).classList.remove("hidden");
  }

  function closeModal(id) {
    $(id).classList.add("hidden");
  }

  async function loadInitial() {
    const [cfg, modelData] = await Promise.all([api("/api/config"), api("/api/models")]);
    state.config = cfg;
    state.models = modelData.models || [];
    $("folder-input").value = cfg.watch_dir || "";
    await scanFolder(cfg.watch_dir);
    startJobPolling();
  }

  async function scanFolder(folder) {
    const status = $("library-status");
    status.textContent = "Scanning folder with ffprobe...";
    status.classList.remove("hidden");
    try {
      const url = folder ? `/api/scan?folder=${encodeURIComponent(folder)}` : "/api/scan";
      const data = await api(url);
      state.videos = data.videos || [];
      $("count-total").textContent = data.counts.total;
      $("count-missing").textContent = data.counts.missing + data.counts.embedded_image;
      $("count-embedded").textContent = data.counts.embedded_text;
      $("count-ready").textContent = data.counts.ready;
      status.classList.add("hidden");
      renderMovies();
    } catch (err) {
      status.textContent = err.message;
      state.videos = [];
      renderMovies();
    }
  }

  function renderMovies() {
    const list = $("movie-list");
    const empty = $("empty-state");
    const q = state.search.trim().toLowerCase();

    const filtered = state.videos.filter((v) => {
      if (state.filter === "missing" && v.status !== "missing" && v.status !== "embedded_image") {
        return false;
      }
      if (state.filter === "embedded_text" && v.status !== "embedded_text") return false;
      if (state.filter === "ready" && v.status !== "ready") return false;
      if (q && !v.query.toLowerCase().includes(q) && !v.name.toLowerCase().includes(q)) return false;
      return true;
    });

    if (!filtered.length) {
      list.innerHTML = "";
      empty.classList.remove("hidden");
      return;
    }
    empty.classList.add("hidden");

    list.innerHTML = filtered
      .map((v, idx) => {
        const audioLabel = (v.audio_tracks || [])
          .slice(0, 3)
          .map((t) => `${(t.language || "und").toUpperCase()} ${t.codec || ""}`.trim())
          .join(" · ");

        const actions = [];
        if (v.status === "embedded_text" && v.recommended_extract_index !== null) {
          actions.push(
            `<button class="btn btn-sm btn-extract" data-action="extract" data-path="${escapeHtml(v.path)}" data-stream="${v.recommended_extract_index}">Extract .srt (&lt;1s)</button>`
          );
        }
        if (v.status === "ready" && v.primary_srt) {
          actions.push(
            `<button class="btn btn-sm btn-secondary" data-action="edit" data-path="${escapeHtml(v.path)}" data-srt="${escapeHtml(v.primary_srt)}">Edit / Sync</button>`
          );
          actions.push(
            `<button class="btn btn-sm btn-ghost" data-action="mux" data-path="${escapeHtml(v.path)}" data-srt="${escapeHtml(v.primary_srt)}">Mux MKV</button>`
          );
        } else {
          actions.push(
            `<button class="btn btn-sm btn-secondary" data-action="online" data-path="${escapeHtml(v.path)}">Search Online</button>`
          );
        }
        actions.push(
          `<button class="btn btn-sm btn-primary" data-action="ai" data-path="${escapeHtml(v.path)}">${v.status === "ready" ? "Regenerate" : "AI Generate"}</button>`
        );

        return `
          <article class="movie-row" role="listitem">
            <div class="movie-info">
              <div class="movie-title-line">
                <h3 class="movie-title">${escapeHtml(v.query)}</h3>
                ${v.year ? `<span class="movie-year">${v.year}</span>` : ""}
                ${statusBadge(v.status, v.has_pgs)}
              </div>
              <p class="movie-filename" title="${escapeHtml(v.name)}">${escapeHtml(v.name)}</p>
              <div class="movie-meta">
                <span>${fmtDuration(v.duration)}</span>
                <span>${fmtSize(v.size_bytes)}</span>
                ${audioLabel ? `<span>Audio: ${escapeHtml(audioLabel)}</span>` : ""}
                ${v.primary_srt ? `<span>SRT: ${escapeHtml(v.external_subtitles[0].name)}</span>` : ""}
              </div>
            </div>
            <div class="movie-actions">${actions.join("")}</div>
          </article>`;
      })
      .join("");
  }

  function findVideo(path) {
    return state.videos.find((v) => v.path === path);
  }

  async function handleExtract(path, streamIndex) {
    try {
      showToast("Extracting embedded English subtitle...");
      const res = await api("/api/extract", {
        method: "POST",
        body: JSON.stringify({ video_path: path, stream_index: Number(streamIndex) }),
      });
      showToast(`Extracted ${res.output_path.split(/[\\/]/).pop()}`);
      await scanFolder($("folder-input").value.trim());
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function populateAiModels() {
    const task = $("ai-task").value;
    const select = $("ai-model");
    const note = $("ai-translate-note");
    note.style.display = task === "translate" ? "block" : "none";

    const eligible = task === "auto"
      ? state.models.filter((m) => m.tasks.includes("translate"))
      : state.models.filter((m) => m.tasks.includes(task));
    select.innerHTML = eligible
      .map((m) => {
        const disabled = m.provider === "groq" && !m.available;
        const suffix = disabled ? " — add Groq key in Settings" : m.download_mb ? ` (~${m.download_mb} MB)` : "";
        return `<option value="${escapeHtml(m.id)}" ${disabled ? "disabled" : ""}>${escapeHtml(m.label)}${suffix}</option>`;
      })
      .join("");

    const groqAvailable = [...select.options].some((o) => o.value === "groq-large-v3" && !o.disabled);
    const preferred = groqAvailable
      ? "groq-large-v3"
      : task === "translate"
        ? "medium"
        : "distil-small.en";
    if ([...select.options].some((o) => o.value === preferred && !o.disabled)) {
      select.value = preferred;
    }
    updateModelHint();
  }

  function updateModelHint() {
    const id = $("ai-model").value;
    const m = state.models.find((x) => x.id === id);
    $("ai-model-hint").textContent = m ? m.speed_hint : "";
  }

  function openAiModal(video) {
    state.activeVideo = video;
    $("ai-file-label").textContent = video.name;

    const tracks = video.audio_tracks || [];
    $("ai-task").value = "auto";
    $("ai-language").value = "auto";

    const trackSel = $("ai-audio-track");
    if (tracks.length > 0) {
      trackSel.innerHTML = tracks
        .map((t) => {
          const desc = [`#${t.index}`, (t.language || "und").toUpperCase(), t.codec, t.title].filter(Boolean).join(" · ");
          return `<option value="${t.index}">${escapeHtml(desc)}</option>`;
        })
        .join("");
      $("ai-audio-track-wrap").style.display = "flex";
    } else {
      trackSel.innerHTML = "";
      $("ai-audio-track-wrap").style.display = "none";
    }

    populateAiModels();
    openModal("modal-ai");
  }

  async function submitAiForm(e) {
    e.preventDefault();
    if (!state.activeVideo) return;
    const trackVal = $("ai-audio-track").value;
    try {
      await api("/api/jobs/generate", {
        method: "POST",
        body: JSON.stringify({
          video_path: state.activeVideo.path,
          model_id: $("ai-model").value,
          task: $("ai-task").value,
          language: $("ai-language").value,
          audio_stream_index: trackVal !== "" ? Number(trackVal) : null,
        }),
      });
      closeModal("modal-ai");
      showToast("AI subtitle job started.");
      await pollJobs();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function openOnlineModal(video) {
    state.activeVideo = video;
    $("online-query").value = video.query;
    $("online-year").value = video.year || "";
    $("online-results").innerHTML = "";
    $("online-notes").innerHTML = "";
    openModal("modal-online");
    runOnlineSearch();
  }

  async function runOnlineSearch(e) {
    if (e) e.preventDefault();
    const query = $("online-query").value.trim();
    const yearRaw = $("online-year").value.trim();
    if (!query) return;
    $("online-results").innerHTML = `<p class="field-hint">Searching subtitle providers...</p>`;
    $("online-notes").innerHTML = "";
    try {
      const data = await api("/api/online/search", {
        method: "POST",
        body: JSON.stringify({
          video_path: state.activeVideo?.path || null,
          query,
          year: yearRaw ? Number(yearRaw) : null,
        }),
      });
      const notes = data.provider_notes || [];
      $("online-notes").innerHTML = notes.map((n) => `<div>&bull; ${escapeHtml(n)}</div>`).join("");

      const results = data.results || [];
      if (!results.length) {
        $("online-results").innerHTML = `<div class="modal-callout">No online subtitles matched. You can tweak the title/year above, add a free SubDL/OpenSubtitles key in Settings, or use <strong>AI Generate</strong>.</div>`;
        return;
      }

      $("online-results").innerHTML = results
        .map(
          (r, i) => `
          <div class="online-item">
            <div>
              <div class="online-item-title">${escapeHtml(r.title)}</div>
              <div class="online-item-meta">${escapeHtml(r.provider)}${r.hash_match ? " · Exact Hash Match" : ""}${r.hi ? " · HI" : ""}${r.author ? ` · by ${escapeHtml(r.author)}` : ""}</div>
            </div>
            <button class="btn btn-sm btn-primary" data-dl-idx="${i}">Download</button>
          </div>`
        )
        .join("");

      $("online-results").querySelectorAll("[data-dl-idx]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const item = results[Number(btn.dataset.dlIdx)];
          btn.disabled = true;
          btn.textContent = "Downloading...";
          try {
            const res = await api("/api/online/download", {
              method: "POST",
              body: JSON.stringify({ video_path: state.activeVideo.path, result: item }),
            });
            closeModal("modal-online");
            showToast(`Saved ${res.output_path.split(/[\\/]/).pop()}`);
            await scanFolder($("folder-input").value.trim());
          } catch (err) {
            btn.disabled = false;
            btn.textContent = "Download";
            showToast(err.message, true);
          }
        });
      });
    } catch (err) {
      $("online-results").innerHTML = `<p class="field-hint">${escapeHtml(err.message)}</p>`;
    }
  }

  async function openEditorModal(videoPath, srtPath) {
    state.activeMuxVideoPath = videoPath;
    state.activeSrtPath = srtPath;
    $("editor-title").textContent = srtPath.split(/[\\/]/).pop();
    $("editor-textarea").value = "Loading subtitle file...";
    openModal("modal-editor");
    try {
      const data = await api(`/api/subtitle?path=${encodeURIComponent(srtPath)}`);
      $("editor-textarea").value = data.content || "";
    } catch (err) {
      $("editor-textarea").value = "";
      showToast(err.message, true);
    }
  }

  async function applyShift(offsetSeconds) {
    if (!state.activeSrtPath || !offsetSeconds) return;
    try {
      const data = await api("/api/subtitle/shift", {
        method: "POST",
        body: JSON.stringify({ srt_path: state.activeSrtPath, offset_seconds: offsetSeconds }),
      });
      $("editor-textarea").value = data.content;
      showToast(`Shifted all timestamps by ${offsetSeconds > 0 ? "+" : ""}${offsetSeconds}s`);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleMux(videoPath, srtPath) {
    try {
      showToast("Muxing subtitles into .subbed.mkv (lossless)...");
      const data = await api("/api/mux", {
        method: "POST",
        body: JSON.stringify({ video_path: videoPath, srt_path: srtPath }),
      });
      showToast(`Created ${data.output_path.split(/[\\/]/).pop()}`);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function openSettingsModal() {
    const cfg = await api("/api/config");
    state.config = cfg;
    $("cfg-watch-dir").value = cfg.watch_dir || "";
    $("cfg-cpu-threads").value = cfg.cpu_threads || 4;
    $("cfg-subdl").value = cfg.subdl_api_key || "";
    $("cfg-os").value = cfg.opensubtitles_api_key || "";
    $("cfg-groq").value = cfg.groq_api_key || "";
    openModal("modal-settings");
  }

  async function saveSettings(e) {
    e.preventDefault();
    try {
      const updated = await api("/api/config", {
        method: "POST",
        body: JSON.stringify({
          watch_dir: $("cfg-watch-dir").value.trim(),
          cpu_threads: Number($("cfg-cpu-threads").value) || 4,
          subdl_api_key: $("cfg-subdl").value,
          opensubtitles_api_key: $("cfg-os").value,
          groq_api_key: $("cfg-groq").value,
        }),
      });
      state.config = updated;
      const modelData = await api("/api/models");
      state.models = modelData.models || [];
      $("folder-input").value = updated.watch_dir;
      closeModal("modal-settings");
      showToast("Settings saved.");
      await scanFolder(updated.watch_dir);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function pollJobs() {
    try {
      const data = await api("/api/jobs");
      const allJobs = data.jobs || [];
      const visible = allJobs.filter((j) => !state.hiddenJobs.has(j.id));
      const drawer = $("job-drawer");
      if (!visible.length) {
        drawer.classList.add("hidden");
        return;
      }
      drawer.classList.remove("hidden");

      let shouldRescan = false;
      visible.forEach((j) => {
        if (j.status === "done" && !state.seenDoneJobs.has(j.id)) {
          state.seenDoneJobs.add(j.id);
          shouldRescan = true;
          showToast(`Subtitles ready for ${j.video_name}`);
        }
      });

      const activeCount = visible.filter((j) => ["queued", "extracting_audio", "loading_model", "running"].includes(j.status)).length;
      $("job-drawer-title").textContent = activeCount > 0 ? `Processing (${activeCount} active)` : "Recent Jobs";

      $("job-list").innerHTML = visible
        .map((j) => {
          const isRunning = ["queued", "extracting_audio", "loading_model", "running"].includes(j.status);
          const stageLabel = {
            queued: "Queued",
            extracting_audio: "Extracting audio...",
            loading_model: `Loading ${j.model_id}...`,
            running: `${j.progress.toFixed(1)}% · ${fmtClock(j.current_time)} / ${fmtClock(j.duration)}${j.eta_seconds ? ` · ETA ${fmtClock(j.eta_seconds)}` : ""}`,
            done: `Done · ${j.segment_count} cues${j.detected_language ? ` (${j.detected_language})` : ""}`,
            cancelled: "Cancelled",
            error: `Error: ${j.error || "failed"}`,
          }[j.status] || j.status;
          const preview = j.preview_lines?.length ? j.preview_lines[j.preview_lines.length - 1] : "";
          return `
            <div class="job-card">
              <div class="job-top">
                <div class="job-name" title="${escapeHtml(j.video_name)}">${escapeHtml(j.video_name)}</div>
                ${isRunning ? `<button class="btn btn-sm btn-danger" data-cancel="${j.id}">Cancel</button>` : ""}
              </div>
              <div class="job-sub">${escapeHtml(stageLabel)}</div>
              <div class="progress-track">
                <div class="progress-fill ${j.status}" style="width: ${Math.max(2, Math.min(100, j.progress))}%"></div>
              </div>
              ${preview && isRunning ? `<div class="job-preview">"${escapeHtml(preview)}"</div>` : ""}
            </div>`;
        })
        .join("");

      $("job-list").querySelectorAll("[data-cancel]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await api(`/api/jobs/${btn.dataset.cancel}/cancel`, { method: "POST" });
          await pollJobs();
        });
      });

      if (shouldRescan) {
        await scanFolder($("folder-input").value.trim());
      }
    } catch {
      // Quietly ignore transient polling failures
    }
  }

  function startJobPolling() {
    clearInterval(state.pollTimer);
    state.pollTimer = setInterval(pollJobs, 1200);
  }

  // Event bindings
  $("folder-form").addEventListener("submit", (e) => {
    e.preventDefault();
    scanFolder($("folder-input").value.trim());
  });

  $("btn-settings").addEventListener("click", openSettingsModal);
  $("settings-form").addEventListener("submit", saveSettings);
  $("ai-task").addEventListener("change", populateAiModels);
  $("ai-model").addEventListener("change", updateModelHint);
  $("ai-form").addEventListener("submit", submitAiForm);
  $("online-search-form").addEventListener("submit", runOnlineSearch);

  $("btn-editor-save").addEventListener("click", async () => {
    if (!state.activeSrtPath) return;
    try {
      await api("/api/subtitle/save", {
        method: "POST",
        body: JSON.stringify({ srt_path: state.activeSrtPath, content: $("editor-textarea").value }),
      });
      showToast("Saved subtitle edits.");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  $("btn-editor-mux").addEventListener("click", () => {
    if (state.activeMuxVideoPath && state.activeSrtPath) {
      handleMux(state.activeMuxVideoPath, state.activeSrtPath);
    }
  });

  document.querySelectorAll("[data-shift]").forEach((btn) => {
    btn.addEventListener("click", () => applyShift(Number(btn.dataset.shift)));
  });

  $("btn-custom-shift").addEventListener("click", () => {
    applyShift(Number($("custom-shift").value));
  });

  $("btn-polish-srt").addEventListener("click", async () => {
    if (!state.activeSrtPath) return;
    const btn = $("btn-polish-srt");
    btn.disabled = true;
    btn.textContent = "Polishing...";
    try {
      const data = await api("/api/subtitle/polish", {
        method: "POST",
        body: JSON.stringify({ srt_path: state.activeSrtPath }),
      });
      $("editor-textarea").value = data.content;
      showToast(`Polished ${data.updated_cues} subtitle cue(s).`);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Polish Punctuation";
    }
  });

  $("job-drawer-toggle").addEventListener("click", () => {
    document.querySelectorAll("#job-list .job-card").forEach(() => {});
    api("/api/jobs").then((d) => {
      (d.jobs || []).forEach((j) => {
        if (["done", "error", "cancelled"].includes(j.status)) state.hiddenJobs.add(j.id);
      });
      pollJobs();
    });
  });

  $("filter-input").addEventListener("input", (e) => {
    state.search = e.target.value;
    renderMovies();
  });

  document.querySelectorAll(".stat-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".stat-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      state.filter = pill.dataset.filter;
      renderMovies();
    });
  });

  document.querySelectorAll("[data-close]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.close));
  });

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) backdrop.classList.add("hidden");
    });
  });

  $("movie-list").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-action]");
    if (!btn) return;
    const action = btn.dataset.action;
    const path = btn.dataset.path;
    const video = findVideo(path);
    if (action === "extract") {
      handleExtract(path, btn.dataset.stream);
    } else if (action === "ai" && video) {
      openAiModal(video);
    } else if (action === "online" && video) {
      openOnlineModal(video);
    } else if (action === "edit") {
      openEditorModal(path, btn.dataset.srt);
    } else if (action === "mux") {
      handleMux(path, btn.dataset.srt);
    }
  });

  loadInitial();
})();
