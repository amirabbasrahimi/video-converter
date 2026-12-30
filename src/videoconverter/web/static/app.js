const $ = (id) => document.getElementById(id);
const state = {
  files: [], jobId: null, uploadXhr: null, busy: false, polling: false,
  currentFolder: null, currentFolderWritable: false, toastTimer: null,
  containerized: false, ffmpegAvailable: false, trimEditingIndex: null, trimPreviewUrl: null,
  trimDuration: 0, trimStart: 0, trimEnd: 0, trimMetadataReady: false,
  trimPreviewId: null, trimFallbackAttempted: false, trimFallbackActive: false, trimSession: 0,
  compressionProfile: "balanced",
};
const VIDEO_EXTENSIONS = new Set([
  ".3g2", ".3gp", ".asf", ".avi", ".flv", ".m2ts", ".m4v", ".mkv",
  ".mov", ".mp4", ".mpeg", ".mpg", ".mts", ".ogv", ".ts", ".vob", ".webm", ".wmv",
]);

function extension(name) {
  const index = name.lastIndexOf(".");
  return index >= 0 ? name.slice(index).toLowerCase() : "";
}
function stem(name) {
  const ext = extension(name);
  return ext ? name.slice(0, -ext.length) : name;
}
function formatBytes(bytes) {
  if (!Number.isFinite(bytes)) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let size = bytes, index = 0;
  while (size >= 1024 && index < units.length - 1) { size /= 1024; index += 1; }
  return size.toFixed(1) + " " + units[index];
}
function formatTime(value) {
  const centiseconds = Math.max(0, Math.round((Number(value) || 0) * 100));
  const hours = Math.floor(centiseconds / 360000);
  const minutes = Math.floor((centiseconds % 360000) / 6000);
  const seconds = Math.floor((centiseconds % 6000) / 100);
  const fraction = String(centiseconds % 100).padStart(2, "0");
  const pad = (part) => String(part).padStart(2, "0");
  return (hours ? pad(hours) + ":" : "") + pad(minutes) + ":" + pad(seconds) + "." + fraction;
}
function readVideoDuration(file) {
  return new Promise((resolve) => {
    const video = document.createElement("video");
    const url = URL.createObjectURL(file);
    let settled = false;
    const finish = (duration) => {
      if (settled) return;
      settled = true;
      video.removeAttribute("src");
      video.load();
      URL.revokeObjectURL(url);
      resolve(Number.isFinite(duration) && duration > 0 ? duration : null);
    };
    video.preload = "metadata";
    video.onloadedmetadata = () => finish(video.duration);
    video.onerror = () => finish(null);
    video.src = url;
  });
}
function estimateFileSize(item) {
  const codec = $("codec").value;
  const quality = Number($("quality").value);
  const preset = $("preset").value;
  const base = { h264: [0.45, 0.95, 23], h265: [0.30, 0.80, 28], vp9: [0.30, 0.85, 32], av1: [0.22, 0.72, 35] }[codec];
  if (!base) return null;
  let durationRatio = 1;
  if (item.sourceDuration && item.trimEnd !== null) {
    durationRatio = Math.max(0, Math.min(1, (item.trimEnd - item.trimStart) / item.sourceDuration));
  }
  const presetFactor = { ultrafast: 1.35, veryfast: 1.20, fast: 1.10, medium: 1, slow: 0.94, slower: 0.90 }[preset] || 1;
  const crfFactor = Math.pow(2, (base[2] - quality) / 6);
  const sourceBytes = item.file.size * durationRatio;
  return [
    Math.max(1, Math.round(sourceBytes * base[0] * crfFactor * presetFactor)),
    Math.max(1, Math.round(sourceBytes * base[1] * crfFactor * presetFactor)),
  ];
}
function updateSizeEstimates() {
  const estimates = state.files.map(estimateFileSize).filter(Boolean);
  if (!estimates.length) {
    $("size-estimate").textContent = "Add a video to estimate the output size.";
    return;
  }
  const low = estimates.reduce((sum, range) => sum + range[0], 0);
  const high = estimates.reduce((sum, range) => sum + range[1], 0);
  const ready = state.files.filter((item) => item.sourceDuration).length;
  $("size-estimate").replaceChildren();
  const strong = document.createElement("strong");
  strong.textContent = "Estimated total: " + formatBytes(low) + "–" + formatBytes(high);
  const small = document.createElement("small");
  small.textContent = (ready === state.files.length
    ? "Based on the selected videos, trim ranges, codec, CRF and preset."
    : "Preliminary estimate from source file sizes; duration metadata is not available for every file.")
    + " Actual output varies with scene complexity, resolution and audio.";
  $("size-estimate").append(strong, small);
}
function reportClientError(message, details = {}) {
  const payload = {
    level: "error",
    message: String(message || "Unknown browser error").slice(0, 1000),
    stack: String(details.stack || "").slice(0, 2500),
    source: String(details.source || "browser").slice(0, 300),
  };
  fetch("/api/logs/client", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    keepalive: true,
  }).catch(() => {});
}
function notify(message, error = false) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.toggle("error", error);
  toast.classList.add("show");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove("show"), 3600);
}
function setBusy(busy) {
  state.busy = busy;
  $("start-conversion").disabled = busy || !state.ffmpegAvailable || state.files.length === 0 || !$("output-dir").value.trim();
  ["codec", "container", "preset", "quality", "mode", "target-size", "browse-folder", "file-input", "choose-files", "clear-queue", "output-dir"].forEach((id) => { $(id).disabled = busy; });
  document.querySelectorAll(".compression-preset input, .name-input, .remove-file, .trim-open").forEach((el) => { el.disabled = busy; });
}
function updateQualityLabel() {
  const value = Number($("quality").value);
  const codec = $("codec").value;
  const label = codec === "av1"
    ? value <= 32 ? "Higher quality" : value <= 42 ? "Balanced" : "Smaller files"
    : codec === "vp9"
    ? value <= 27 ? "Higher quality" : value <= 35 ? "Balanced" : "Smaller files"
    : codec === "h265"
      ? value <= 23 ? "Higher quality" : value <= 31 ? "Balanced" : "Smaller files"
      : value <= 20 ? "Higher quality" : value <= 25 ? "Balanced" : "Smaller files";
  $("quality-value").textContent = value + " · " + label;
}
function qualityForProfile(codec, profile) {
  const values = {
    h264: { smaller: 28, balanced: 23, quality: 19 },
    h265: { smaller: 34, balanced: 28, quality: 22 },
    vp9: { smaller: 40, balanced: 32, quality: 26 },
    av1: { smaller: 45, balanced: 40, quality: 35 },
  };
  return values[codec][profile];
}
function renderCompressionProfile() {
  document.querySelectorAll(".compression-preset").forEach((card) => {
    const radio = card.querySelector("input");
    card.classList.toggle("is-selected", radio.checked);
  });
}
function applyCompressionProfile(profile) {
  if (!["smaller", "balanced", "quality"].includes(profile)) return;
  state.compressionProfile = profile;
  const codec = $("codec").value;
  $("quality").value = String(qualityForProfile(codec, profile));
  $("preset").value = "medium";
  renderCompressionProfile();
  updateQualityLabel();
  renderQueue();
}
function markCompressionCustom() {
  state.compressionProfile = "custom";
  document.querySelectorAll(".compression-preset input").forEach((radio) => { radio.checked = false; });
  renderCompressionProfile();
}
function addFiles(fileList) {
  let added = 0;
  for (const file of fileList) {
    if (!VIDEO_EXTENSIONS.has(extension(file.name))) continue;
    const duplicate = state.files.some((item) => item.file.name === file.name && item.file.size === file.size && item.file.lastModified === file.lastModified);
    if (duplicate) continue;
    const item = {
      file, outputName: stem(file.name) + "_compressed", status: "Queued",
      trimStart: 0, trimEnd: null, trimDuration: null, sourceDuration: null,
    };
    state.files.push(item);
    readVideoDuration(file).then((duration) => {
      item.sourceDuration = duration;
      renderQueue();
    });
    added += 1;
  }
  renderQueue();
  if (added) notify(added + " video" + (added === 1 ? "" : "s") + " added to the queue.");
  else if (fileList.length) notify("No new supported video files were added.", true);
}
function renderQueue() {
  const body = $("queue-body");
  body.replaceChildren();
  $("queue-count").textContent = state.files.length + " VIDEO" + (state.files.length === 1 ? "" : "S");
  $("queue-wrap").classList.toggle("hidden", state.files.length === 0);
  $("dropzone").classList.toggle("hidden", state.files.length > 0);
  state.files.forEach((item, index) => {
    const row = document.createElement("tr");
    const nameCell = document.createElement("td");
    const fileName = document.createElement("div"); fileName.className = "file-name";
    const chip = document.createElement("span"); chip.className = "video-chip"; chip.textContent = "▶";
    const labels = document.createElement("div");
    const title = document.createElement("div"); title.className = "file-title"; title.textContent = item.file.name; title.title = item.file.name;
    const subtitle = document.createElement("div"); subtitle.className = "file-subtitle";
    const formatLabel = extension(item.file.name).replace(".", "").toUpperCase() || "VIDEO";
    const trimLabel = item.trimStart > 0 || item.trimEnd !== null
      ? " · Trim " + formatTime(item.trimStart || 0) + "–" + (item.trimEnd === null ? "End" : formatTime(item.trimEnd))
      : "";
    const estimate = estimateFileSize(item);
    const estimateLabel = estimate ? " · Est. " + formatBytes(estimate[0]) + "–" + formatBytes(estimate[1]) : "";
    subtitle.textContent = formatLabel + trimLabel + estimateLabel;
    labels.append(title, subtitle); fileName.append(chip, labels); nameCell.append(fileName);

    const sizeCell = document.createElement("td"); sizeCell.className = "muted"; sizeCell.textContent = formatBytes(item.file.size);
    const outputCell = document.createElement("td");
    const outputInput = document.createElement("input"); outputInput.className = "name-input"; outputInput.type = "text";
    outputInput.value = item.outputName; outputInput.setAttribute("aria-label", "Output filename for " + item.file.name);
    outputInput.addEventListener("input", () => { item.outputName = outputInput.value; });
    outputCell.append(outputInput);

    const statusCell = document.createElement("td"); statusCell.className = "row-status"; statusCell.textContent = item.status;
    if (item.status.toLowerCase() === "completed") statusCell.classList.add("completed");
    if (item.status.toLowerCase() === "failed") statusCell.classList.add("failed");

    const actionCell = document.createElement("td");
    const actions = document.createElement("div"); actions.className = "queue-actions";
    const hasTrim = item.trimStart > 0 || item.trimEnd !== null;
    const trim = document.createElement("button");
    trim.className = "trim-open" + (hasTrim ? " has-trim" : "");
    trim.type = "button";
    trim.textContent = hasTrim ? "Edit trim" : "Trim";
    trim.setAttribute("aria-label", "Trim " + item.file.name);
    trim.addEventListener("click", () => openTrimEditor(index));
    const remove = document.createElement("button"); remove.className = "remove-file"; remove.type = "button"; remove.textContent = "×";
    remove.setAttribute("aria-label", "Remove " + item.file.name);
    remove.addEventListener("click", () => { state.files.splice(index, 1); renderQueue(); setBusy(false); });
    actions.append(trim, remove);
    actionCell.append(actions);
    row.append(nameCell, sizeCell, outputCell, statusCell, actionCell); body.append(row);
  });
  setBusy(state.busy || Boolean(state.jobId));
  updateSizeEstimates();
}
function updateTrimUi() {
  if (!state.trimMetadataReady || !state.trimDuration) return;
  const duration = state.trimDuration;
  const start = state.trimStart;
  const end = state.trimEnd;
  $("trim-start-slider").value = String(start);
  $("trim-end-slider").value = String(end);
  $("trim-start-time").textContent = formatTime(start);
  $("trim-end-time").textContent = formatTime(end);
  $("trim-full-duration").textContent = formatTime(duration);
  $("trim-selected-duration").textContent = formatTime(end - start);
  const left = Math.max(0, Math.min(100, start / duration * 100));
  const right = Math.max(left, Math.min(100, end / duration * 100));
  $("trim-selected-track").style.left = left + "%";
  $("trim-selected-track").style.width = (right - left) + "%";
}
async function createServerTrimPreview() {
  if (state.trimEditingIndex === null || state.trimFallbackAttempted) return;
  const index = state.trimEditingIndex;
  const session = state.trimSession;
  const item = state.files[index];
  if (!item) return;
  state.trimFallbackAttempted = true;
  state.trimMetadataReady = false;
  state.trimDuration = 0;
  $("apply-trim").disabled = true;
  $("trim-start-slider").disabled = true;
  $("trim-end-slider").disabled = true;
  $("trim-help").textContent = "Preparing a compatible preview on this device…";
  const form = new FormData();
  form.append("file", item.file, item.file.name);
  try {
    const result = await api("/api/trim-preview", { method: "POST", body: form });
    if (session !== state.trimSession || state.trimEditingIndex !== index || !$("trim-dialog").open) {
      fetch("/api/trim-preview/" + encodeURIComponent(result.id), { method: "DELETE", keepalive: true }).catch(() => {});
      return;
    }
    state.trimPreviewId = result.id;
    state.trimDuration = Number(result.duration);
    state.trimFallbackActive = true;
    if (state.trimPreviewUrl) {
      const oldUrl = state.trimPreviewUrl;
      $("trim-video").removeAttribute("src");
      $("trim-video").load();
      URL.revokeObjectURL(oldUrl);
      state.trimPreviewUrl = null;
    }
    $("trim-video").src = result.preview_url;
    $("trim-video").load();
  } catch (error) {
    if (session !== state.trimSession) return;
    $("trim-help").textContent = "Preview could not be prepared. " + error.message;
    $("apply-trim").disabled = true;
    reportClientError("Server-side trim preview failed: " + error.message, { source: "trim preview fallback" });
  }
}
function releaseTrimPreview() {
  const video = $("trim-video");
  video.pause();
  video.removeAttribute("src");
  video.load();
  if (state.trimPreviewUrl) URL.revokeObjectURL(state.trimPreviewUrl);
  state.trimPreviewUrl = null;
  if (state.trimPreviewId) {
    const previewId = state.trimPreviewId;
    state.trimPreviewId = null;
    fetch("/api/trim-preview/" + encodeURIComponent(previewId), { method: "DELETE", keepalive: true }).catch(() => {});
  }
  state.trimSession += 1;
  state.trimEditingIndex = null;
  state.trimDuration = 0;
  state.trimMetadataReady = false;
  state.trimFallbackAttempted = false;
  state.trimFallbackActive = false;
}
function openTrimEditor(index) {
  if (state.busy || !state.files[index]) return;
  releaseTrimPreview();
  const item = state.files[index];
  state.trimEditingIndex = index;
  state.trimStart = item.trimStart || 0;
  state.trimEnd = 0;
  $("trim-video-name").textContent = item.file.name;
  $("trim-help").textContent = "Loading video preview…";
  $("apply-trim").disabled = true;
  $("trim-start-slider").disabled = true;
  $("trim-end-slider").disabled = true;
  $("trim-dialog").showModal();
  state.trimPreviewUrl = URL.createObjectURL(item.file);
  const video = $("trim-video");
  video.src = state.trimPreviewUrl;
  video.load();
}
function closeTrimEditor() {
  if ($("trim-dialog").open) $("trim-dialog").close();
  releaseTrimPreview();
}
function handleTrimMetadata() {
  if (state.trimEditingIndex === null) return;
  const browserDuration = Number($("trim-video").duration);
  const duration = state.trimFallbackActive ? state.trimDuration : browserDuration;
  if (!Number.isFinite(duration) || duration <= 0) {
    createServerTrimPreview();
    return;
  }
  const item = state.files[state.trimEditingIndex];
  if (!item) return;
  state.trimDuration = duration;
  item.sourceDuration = duration;
  state.trimStart = Math.min(item.trimStart || 0, Math.max(0, duration - 0.01));
  state.trimEnd = item.trimEnd === null ? duration : Math.min(item.trimEnd, duration);
  if (state.trimEnd <= state.trimStart) {
    state.trimStart = 0;
    state.trimEnd = duration;
  }
  const step = Math.min(duration, duration >= 60 ? 0.1 : 0.01);
  ["trim-start-slider", "trim-end-slider"].forEach((id) => {
    $(id).min = "0";
    $(id).max = String(duration);
    $(id).step = String(step);
    $(id).disabled = false;
  });
  state.trimMetadataReady = true;
  $("trim-help").textContent = state.trimFallbackActive
    ? "Preview prepared locally. Drag the handles to choose the segment."
    : "Drag the start and end handles. The preview plays only inside the selected segment.";
  $("apply-trim").disabled = false;
  updateTrimUi();
  $("trim-video").currentTime = state.trimStart;
}
function handleTrimStartInput() {
  if (!state.trimMetadataReady) return;
  const minGap = Math.min(state.trimDuration, Math.max(0.01, Math.min(0.1, state.trimDuration / 1000)));
  state.trimStart = Math.min(Number($("trim-start-slider").value), state.trimEnd - minGap);
  $("trim-video").currentTime = state.trimStart;
  updateTrimUi();
}
function handleTrimEndInput() {
  if (!state.trimMetadataReady) return;
  const minGap = Math.min(state.trimDuration, Math.max(0.01, Math.min(0.1, state.trimDuration / 1000)));
  state.trimEnd = Math.max(Number($("trim-end-slider").value), state.trimStart + minGap);
  $("trim-video").currentTime = Math.max(state.trimStart, state.trimEnd - minGap / 2);
  updateTrimUi();
}
function applyTrim() {
  if (!state.trimMetadataReady || state.trimEditingIndex === null) return;
  const item = state.files[state.trimEditingIndex];
  if (!item) return;
  const fullVideo = state.trimStart <= 0.001 && state.trimEnd >= state.trimDuration - 0.001;
  item.trimStart = fullVideo ? 0 : Number(state.trimStart.toFixed(3));
  item.trimEnd = fullVideo ? null : Number(state.trimEnd.toFixed(3));
  item.trimDuration = state.trimDuration;
  closeTrimEditor();
  renderQueue();
  notify(fullVideo ? "Full video selected." : "Visual trim applied to " + item.file.name + ".");
}
function resetTrim() {
  if (!state.trimMetadataReady) return;
  state.trimStart = 0;
  state.trimEnd = state.trimDuration;
  $("trim-video").currentTime = 0;
  updateTrimUi();
}

async function api(url, options = {}) {
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    reportClientError("Network request failed: " + error.message, { stack: error.stack, source: url });
    throw error;
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || "Request failed (" + response.status + ").");
    reportClientError(error.message, {
      stack: error.stack,
      source: (options.method || "GET") + " " + url + " HTTP " + response.status,
    });
    throw error;
  }
  return data;
}
function showProgress() {
  $("progress-panel").classList.remove("hidden");
  $("progress-title").textContent = "Converting your videos";
  $("cancel-job").textContent = "Cancel conversion";
  $("cancel-job").classList.remove("hidden");
  $("open-output").classList.add("hidden");
}
function renderProgress(job) {
  showProgress();
  const elapsed = Math.round(job.elapsed_seconds || 0);
  const eta = job.eta_seconds == null ? "" : " · ETA " + Math.ceil(job.eta_seconds) + "s";
  $("progress-message").textContent = (job.message || "Working…") + " · Elapsed " + elapsed + "s" + eta;
  $("overall-percent").textContent = (job.progress || 0) + "%";
  $("overall-bar").style.width = (job.progress || 0) + "%";
  const list = $("progress-files"); list.replaceChildren();
  job.files.forEach((item) => {
    const row = document.createElement("div"); row.className = "progress-file";
    const label = document.createElement("div"); label.className = "progress-file-name"; label.textContent = item.output_name_final || item.input_name;
    const percent = document.createElement("div"); percent.className = "progress-file-percent";
    percent.textContent = item.status === "completed" ? "100%" : (item.progress || 0) + "%";
    const track = document.createElement("div"); track.className = "mini-track";
    const fill = document.createElement("div"); fill.className = "mini-fill";
    fill.style.width = (item.status === "completed" ? 100 : item.progress || 0) + "%";
    track.append(fill); row.append(label, percent, track);
    const details = [];
    if (item.estimated_size_min && item.estimated_size_max) details.push("Approx. estimate " + formatBytes(item.estimated_size_min) + "–" + formatBytes(item.estimated_size_max));
    if (item.output_size) details.push("Output " + formatBytes(item.output_size));
    if (item.optimized_quality != null) details.push("Optimized CRF " + item.optimized_quality);
    if (item.quality_score != null) details.push("Sample SSIM " + item.quality_score + " / " + item.quality_threshold);
    if (item.quality_full_score != null) details.push("Full-video SSIM " + item.quality_full_score);
    if (item.target_size_deviation_percent != null) details.push("Target deviation " + item.target_size_deviation_percent + "%");
    if (item.fps) details.push(item.fps + " fps");
    if (item.speed) details.push(item.speed);
    if (item.elapsed_seconds) details.push("Elapsed " + Math.round(item.elapsed_seconds) + "s");
    if (details.length) { const meta = document.createElement("div"); meta.className = "file-subtitle"; meta.textContent = details.join(" · "); row.append(meta); }
    if (item.target_warning || item.quality_warning) { const warning = document.createElement("div"); warning.className = "file-subtitle"; warning.textContent = item.target_warning || item.quality_warning; row.append(warning); }
    if (item.error) { const error = document.createElement("div"); error.className = "file-subtitle"; error.textContent = item.error; row.append(error); }
    list.append(row);
  });
  job.files.forEach((item, index) => {
    if (state.files[index]) {
      state.files[index].status = item.status === "completed" ? "Completed"
        : item.status === "failed" ? "Failed" : item.status === "cancelled" ? "Cancelled"
        : item.status === "analyzing" ? "Analyzing quality"
        : item.status === "validating" ? "Validating quality"
        : item.status === "converting" ? "Converting" : "Queued";
    }
  });
  renderQueue();
  const terminal = ["completed", "completed_with_errors", "failed", "cancelled"].includes(job.status);
  if (terminal) {
    state.jobId = null;
    $("cancel-job").classList.add("hidden");
    if (!state.containerized) $("open-output").classList.remove("hidden");
    $("progress-title").textContent = job.status === "completed" ? "Compression complete"
      : job.status === "cancelled" ? "Conversion cancelled"
      : job.status === "failed" ? "Conversion failed" : "Finished with errors";
    $("progress-message").textContent = job.message;
    setBusy(false);
    if (job.status === "completed") notify("All videos were converted successfully.");
    else if (job.status !== "cancelled") {
      notify(job.message || "Some videos could not be converted.", true);
      refreshLogs();
    }
    return true;
  }
  return false;
}
async function pollJob() {
  if (!state.jobId || state.polling) return;
  state.polling = true;
  try {
    const job = await api("/api/jobs/" + state.jobId);
    const finished = renderProgress(job);
    if (finished) state.jobId = null;
  } catch (error) {
    notify(error.message, true); state.jobId = null; setBusy(false);
  } finally { state.polling = false; }
  if (state.jobId) setTimeout(pollJob, 850);
}
function startUpload() {
  if (!state.files.length || state.jobId) return;
  const form = new FormData();
  state.files.forEach((item) => form.append("files", item.file, item.file.name));
  form.append("output_names", JSON.stringify(state.files.map((item) => item.outputName)));
  form.append("output_dir", $("output-dir").value.trim());
  form.append("codec", $("codec").value);
  form.append("container", $("container").value);
  form.append("quality", $("quality").value);
  form.append("preset", $("preset").value);
  form.append("mode", $("mode").value);
  form.append("quality_threshold", ({ smaller: 0.99, balanced: 0.995, quality: 0.997 })[state.compressionProfile] || 0.985);
  form.append("trim_ranges", JSON.stringify(state.files.map((item) => ({
    start: item.trimStart || 0,
    end: item.trimEnd,
  }))));
  if ($("mode").value === "target") form.append("target_size_mb", $("target-size").value);
  const xhr = new XMLHttpRequest(); xhr.open("POST", "/api/jobs");
  setBusy(true); showProgress();
  $("progress-title").textContent = "Preparing videos";
  $("progress-message").textContent = "Sending files to the local processor. No internet upload is involved.";
  $("cancel-job").textContent = "Cancel upload"; $("cancel-job").classList.remove("hidden");
  $("progress-files").replaceChildren();
  $("overall-bar").style.width = "0%"; $("overall-percent").textContent = "0%";
  xhr.upload.addEventListener("progress", (event) => {
    if (!event.lengthComputable) return;
    const percent = Math.round(event.loaded / event.total * 100);
    $("overall-bar").style.width = percent + "%"; $("overall-percent").textContent = percent + "%";
    $("progress-message").textContent = "Preparing local files · " + formatBytes(event.loaded) + " / " + formatBytes(event.total);
  });
  state.uploadXhr = xhr;
  xhr.addEventListener("load", () => {
    state.uploadXhr = null;
    let result = {}; try { result = JSON.parse(xhr.responseText); } catch { /* invalid response */ }
    if (xhr.status < 200 || xhr.status >= 300) {
      reportClientError(result.detail || "Could not start conversion.", {
        source: "POST /api/jobs HTTP " + xhr.status,
      });
      notify(result.detail || "Could not start conversion.", true); $("progress-panel").classList.add("hidden"); setBusy(false); return;
    }
    state.jobId = result.id; pollJob();
  });
  xhr.addEventListener("error", () => {
    state.uploadXhr = null;
    reportClientError("Could not reach the local VideoConverter service.", { source: "POST /api/jobs upload" });
    notify("Could not reach the local VideoConverter service.", true); $("progress-panel").classList.add("hidden"); setBusy(false);
  });
  xhr.addEventListener("abort", () => {
    state.uploadXhr = null;
    $("cancel-job").classList.add("hidden");
    $("progress-message").textContent = "Upload cancelled.";
    setBusy(false);
  });
  xhr.send(form);
}
async function cancelJob() {
  if (state.uploadXhr) {
    const xhr = state.uploadXhr;
    state.uploadXhr = null;
    xhr.abort();
    return;
  }
  if (!state.jobId) return;
  $("cancel-job").disabled = true;
  try { await api("/api/jobs/" + state.jobId, { method: "DELETE" }); $("progress-message").textContent = "Cancellation requested…"; }
  catch (error) { notify(error.message, true); }
  finally { $("cancel-job").disabled = false; }
}
async function loadDirectory(path = null) {
  const query = path ? "?path=" + encodeURIComponent(path) : "";
  const data = await api("/api/directories" + query);
  state.currentFolder = data.current;
  state.currentFolderWritable = Boolean(data.writable);
  $("folder-current").textContent = data.current; $("folder-current").title = data.current;
  $("folder-access-note").textContent = state.currentFolderWritable
    ? "This folder is writable and can be used for converted files."
    : "This folder is read-only. Choose a writable output folder.";
  $("select-folder").disabled = !state.currentFolderWritable;
  const roots = $("root-list"); roots.replaceChildren();
  const normalizedCurrent = data.current.replaceAll("\\", "/").toLowerCase();
  data.roots.forEach((root) => {
    const option = document.createElement("option"); option.value = root.path; option.textContent = root.path;
    const rootValue = root.path.replaceAll("\\", "/").toLowerCase();
    const normalizedRoot = rootValue.endsWith("/") ? rootValue.slice(0, -1) : rootValue;
    if (normalizedCurrent === normalizedRoot || normalizedCurrent.startsWith(normalizedRoot + "/")) option.selected = true;
    roots.append(option);
  });
  const list = $("folder-list"); list.replaceChildren();
  if (data.parent) {
    const up = document.createElement("button"); up.className = "folder-item"; up.type = "button";
    const glyph = document.createElement("span"); glyph.className = "folder-glyph"; glyph.textContent = "↰";
    const label = document.createElement("span"); label.textContent = "Parent folder";
    up.append(glyph, label); up.addEventListener("click", () => loadDirectory(data.parent).catch((error) => notify(error.message, true)));
    list.append(up);
  }
  if (!data.directories.length) { const empty = document.createElement("div"); empty.className = "empty-folders"; empty.textContent = "No subfolders in this location."; list.append(empty); }
  data.directories.forEach((directory) => {
    const button = document.createElement("button"); button.className = "folder-item"; button.type = "button";
    const glyph = document.createElement("span"); glyph.className = "folder-glyph"; glyph.textContent = "▰";
    const label = document.createElement("span"); label.textContent = directory.name;
    button.append(glyph, label); button.addEventListener("click", () => loadDirectory(directory.path).catch((error) => notify(error.message, true)));
    list.append(button);
  });
}
async function openFolderDialog() {
  try { await loadDirectory(); $("folder-dialog").showModal(); }
  catch (error) { notify(error.message, true); }
}
async function openOutputFolder() {
  try {
    await api("/api/open-output", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: $("output-dir").value.trim() }) });
  } catch (error) { notify(error.message, true); }
}
async function refreshLogs() {
  try {
    const result = await api("/api/logs");
    $("logs-content").textContent = result.lines.length ? result.lines.join("\n") : "No log entries yet.";
  } catch (error) {
    notify(error.message, true);
  }
}
function initEvents() {
  const fileInput = $("file-input");
  $("choose-files").addEventListener("click", () => fileInput.click());
  $("dropzone").addEventListener("click", (event) => { if (!event.target.closest("button")) fileInput.click(); });
  $("dropzone").addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); fileInput.click(); }
  });
  fileInput.addEventListener("change", () => { addFiles(fileInput.files); fileInput.value = ""; });
  ["dragenter", "dragover"].forEach((type) => document.addEventListener(type, (event) => {
    if (!state.busy && event.dataTransfer && event.dataTransfer.types.includes("Files")) {
      event.preventDefault();
      $("dropzone").classList.add("drag-over");
    }
  }));
  ["dragleave", "drop"].forEach((type) => document.addEventListener(type, (event) => {
    if (type === "drop" && event.dataTransfer && event.dataTransfer.files.length) {
      event.preventDefault();
      if (!state.busy) addFiles(event.dataTransfer.files);
    }
    $("dropzone").classList.remove("drag-over");
  }));
  $("clear-queue").addEventListener("click", () => { state.files = []; renderQueue(); $("progress-panel").classList.add("hidden"); });
  $("output-dir").addEventListener("input", () => setBusy(state.busy || Boolean(state.jobId)));
  $("browse-folder").addEventListener("click", openFolderDialog);
  $("close-folder").addEventListener("click", () => $("folder-dialog").close());
  $("folder-cancel").addEventListener("click", () => $("folder-dialog").close());
  $("root-list").addEventListener("change", (event) => loadDirectory(event.target.value).catch((error) => notify(error.message, true)));
  $("select-folder").addEventListener("click", () => { $("output-dir").value = state.currentFolder; $("folder-dialog").close(); setBusy(state.busy || Boolean(state.jobId)); });
  document.querySelectorAll(".compression-preset input").forEach((radio) => {
    radio.addEventListener("change", () => applyCompressionProfile(radio.value));
  });
  $("quality").addEventListener("input", () => {
    markCompressionCustom();
    updateQualityLabel();
    renderQueue();
  });
  $("preset").addEventListener("change", () => {
    markCompressionCustom();
    renderQueue();
  });
  $("container").addEventListener("change", () => {
    if ($("container").value === "webm") $("codec").value = "vp9";
    else if ($("codec").value === "vp9") $("codec").value = "h264";
    $("codec").dispatchEvent(new Event("change"));
  });
  $("codec").addEventListener("change", () => {
    const codec = $("codec").value;
    if (codec === "vp9") $("container").value = "webm";
    else if (codec === "av1" && !["mp4", "mkv"].includes($("container").value)) $("container").value = "mp4";
    else if ($("container").value === "webm") $("container").value = "mp4";
    if (codec === "av1" && $("mode").value === "target") $("mode").value = "smart";
    $("mode").dispatchEvent(new Event("change"));
    $("quality").max = codec === "av1" ? "70" : codec === "h264" || codec === "h265" ? "51" : "63";
    $("quality").min = codec === "av1" ? "1" : codec === "vp9" ? "0" : "18";
    if (state.compressionProfile === "custom") {
      const min = Number($("quality").min);
      const max = Number($("quality").max);
      $("quality").value = String(Math.max(min, Math.min(max, Number($("quality").value))));
      updateQualityLabel();
      renderQueue();
    } else {
      applyCompressionProfile(state.compressionProfile);
    }
  });
  $("mode").addEventListener("change", () => {
    if ($("codec").value === "av1" && $("mode").value === "target") $("mode").value = "smart";
    const target = $("mode").value === "target";
    const manual = $("mode").value === "quality";
    $("target-size-field").classList.toggle("hidden", !target);
    $("quality-field").classList.toggle("hidden", !manual);
  });
  $("refresh-logs").addEventListener("click", refreshLogs);
  document.querySelector(".logs-panel").addEventListener("toggle", (event) => {
    if (event.currentTarget.open) refreshLogs();
  });
  $("close-trim").addEventListener("click", closeTrimEditor);
  $("cancel-trim").addEventListener("click", closeTrimEditor);
  $("apply-trim").addEventListener("click", applyTrim);
  $("reset-trim").addEventListener("click", resetTrim);
  $("trim-start-slider").addEventListener("input", handleTrimStartInput);
  $("trim-end-slider").addEventListener("input", handleTrimEndInput);
  $("trim-video").addEventListener("loadedmetadata", handleTrimMetadata);
  $("trim-video").addEventListener("error", () => {
    if (state.trimEditingIndex === null) return;
    if (!state.trimFallbackAttempted) {
      createServerTrimPreview();
      return;
    }
    $("trim-help").textContent = "The compatible preview could not be played. You can still convert the original file without trimming.";
    reportClientError("Browser could not play the server-generated trim preview.", { source: "trim video element" });
  });
  $("trim-video").addEventListener("play", () => {
    if (state.trimMetadataReady && (
      $("trim-video").currentTime < state.trimStart ||
      $("trim-video").currentTime >= state.trimEnd
    )) $("trim-video").currentTime = state.trimStart;
  });
  $("trim-video").addEventListener("timeupdate", () => {
    if (!state.trimMetadataReady) return;
    const video = $("trim-video");
    if (video.currentTime < state.trimStart) video.currentTime = state.trimStart;
    else if (video.currentTime >= state.trimEnd) {
      video.pause();
      video.currentTime = state.trimStart;
    }
  });
  $("trim-dialog").addEventListener("close", releaseTrimPreview);
  window.addEventListener("error", (event) => {
    reportClientError(event.message || "Uncaught browser error", {
      stack: event.error && event.error.stack,
      source: event.filename || "window error",
    });
  });
  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    reportClientError(reason && reason.message ? reason.message : String(reason), {
      stack: reason && reason.stack,
      source: "unhandled promise rejection",
    });
  });
  $("start-conversion").addEventListener("click", startUpload);
  $("cancel-job").addEventListener("click", cancelJob);
  $("open-output").addEventListener("click", openOutputFolder);
}
async function initialize() {
  initEvents(); updateQualityLabel(); setBusy(false);
  $("mode").dispatchEvent(new Event("change"));
  try {
    const health = await api("/api/health");
    $("version").textContent = "v" + health.version;
    state.containerized = Boolean(health.containerized);
    state.ffmpegAvailable = Boolean(health.ffmpeg_available && health.ffprobe_available);
    const codecAvailability = {
      h264: Boolean(health.h264_available),
      h265: health.h265_available !== false,
      av1: Boolean(health.av1_available),
      vp9: Boolean(health.vp9_available),
    };
    Object.entries(codecAvailability).forEach(([codec, available]) => {
      const option = $("codec").querySelector(`option[value="${codec}"]`);
      if (option) {
        option.disabled = !available;
        if (!available && !option.dataset.baseLabel) option.dataset.baseLabel = option.textContent;
        if (!available) option.textContent = option.dataset.baseLabel + " · Not available in this FFmpeg build";
      }
    });
    if ($( "codec" ).selectedOptions[0]?.disabled) {
      const firstAvailable = [...$("codec").options].find((option) => !option.disabled);
      if (firstAvailable) {
        $("codec").value = firstAvailable.value;
        $("codec").dispatchEvent(new Event("change"));
      }
    }
    if (!state.ffmpegAvailable) {
      notify("FFmpeg and FFprobe are required. Install both executables and ensure they are available on PATH.", true);
    }
    const directories = await api("/api/directories");
    const videos = directories.directories.find((entry) => entry.name === "Videos");
    const containerOutput = directories.roots.find((entry) => entry.path === "/output");
    $("output-dir").value = state.containerized && containerOutput ? containerOutput.path
      : videos ? videos.path : directories.current;
  } catch (error) { notify(error.message, true); }
  setBusy(false); renderQueue();
}
initialize();
