const $ = (id) => document.getElementById(id);
const state = { files: [], jobId: null, uploadXhr: null, busy: false, polling: false, currentFolder: null, toastTimer: null, containerized: false };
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
  $("start-conversion").disabled = busy || state.files.length === 0 || !$("output-dir").value.trim();
  ["codec", "container", "preset", "quality", "mode", "target-size", "trim-start", "trim-end", "browse-folder", "file-input", "choose-files", "clear-queue", "output-dir"].forEach((id) => { $(id).disabled = busy; });
  document.querySelectorAll(".name-input, .remove-file").forEach((el) => { el.disabled = busy; });
}
function updateQualityLabel() {
  const value = Number($("quality").value);
  const label = $("codec").value === "vp9"
    ? value <= 28 ? "Higher quality" : value <= 38 ? "Balanced" : "Smaller files"
    : value <= 20 ? "Higher quality" : value <= 25 ? "Balanced" : "Smaller files";
  $("quality-value").textContent = value + " · " + label;
}
function addFiles(fileList) {
  let added = 0;
  for (const file of fileList) {
    if (!VIDEO_EXTENSIONS.has(extension(file.name))) continue;
    const duplicate = state.files.some((item) => item.file.name === file.name && item.file.size === file.size && item.file.lastModified === file.lastModified);
    if (duplicate) continue;
    state.files.push({ file, outputName: stem(file.name) + "_compressed", status: "Queued" });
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
    const subtitle = document.createElement("div"); subtitle.className = "file-subtitle"; subtitle.textContent = extension(item.file.name).replace(".", "").toUpperCase() || "VIDEO";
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
    const remove = document.createElement("button"); remove.className = "remove-file"; remove.type = "button"; remove.textContent = "×";
    remove.setAttribute("aria-label", "Remove " + item.file.name);
    remove.addEventListener("click", () => { state.files.splice(index, 1); renderQueue(); setBusy(false); });
    actionCell.append(remove);
    row.append(nameCell, sizeCell, outputCell, statusCell, actionCell); body.append(row);
  });
  setBusy(state.busy || Boolean(state.jobId));
}
async function api(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request failed (" + response.status + ").");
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
    if (item.target_size_deviation_percent != null) details.push("Target deviation " + item.target_size_deviation_percent + "%");
    if (item.fps) details.push(item.fps + " fps");
    if (item.speed) details.push(item.speed);
    if (item.elapsed_seconds) details.push("Elapsed " + Math.round(item.elapsed_seconds) + "s");
    if (details.length) { const meta = document.createElement("div"); meta.className = "file-subtitle"; meta.textContent = details.join(" · "); row.append(meta); }
    if (item.target_warning) { const warning = document.createElement("div"); warning.className = "file-subtitle"; warning.textContent = item.target_warning; row.append(warning); }
    if (item.error) { const error = document.createElement("div"); error.className = "file-subtitle"; error.textContent = item.error; row.append(error); }
    list.append(row);
  });
  job.files.forEach((item, index) => {
    if (state.files[index]) {
      state.files[index].status = item.status === "completed" ? "Completed"
        : item.status === "failed" ? "Failed" : item.status === "cancelled" ? "Cancelled"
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
    else if (job.status !== "cancelled") notify(job.message || "Some videos could not be converted.", true);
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
  form.append("trim_start", $("trim-start").value || "0");
  if ($("trim-end").value.trim()) form.append("trim_end", $("trim-end").value);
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
      notify(result.detail || "Could not start conversion.", true); $("progress-panel").classList.add("hidden"); setBusy(false); return;
    }
    state.jobId = result.id; pollJob();
  });
  xhr.addEventListener("error", () => {
    state.uploadXhr = null;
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
  $("folder-current").textContent = data.current; $("folder-current").title = data.current;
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
  $("quality").addEventListener("input", updateQualityLabel);
  $("container").addEventListener("change", () => {
    if ($("container").value === "webm") $("codec").value = "vp9";
    else if ($("codec").value === "vp9") $("codec").value = "h264";
    $("codec").dispatchEvent(new Event("change"));
  });
  $("codec").addEventListener("change", () => {
    if ($("codec").value === "vp9") $("container").value = "webm";
    else if ($("container").value === "webm") $("container").value = "mp4";
    $("quality").max = $("codec").value === "vp9" ? "63" : "30";
    $("quality").min = $("codec").value === "vp9" ? "0" : "18";
    $("quality").value = $("codec").value === "h265" ? "28" : $("codec").value === "vp9" ? "32" : "23";
    updateQualityLabel();
  });
  $("mode").addEventListener("change", () => {
    const target = $("mode").value === "target";
    $("target-size-field").classList.toggle("hidden", !target);
    $("quality-field").classList.toggle("hidden", target);
  });
  $("refresh-logs").addEventListener("click", refreshLogs);
  $("start-conversion").addEventListener("click", startUpload);
  $("cancel-job").addEventListener("click", cancelJob);
  $("open-output").addEventListener("click", openOutputFolder);
}
async function initialize() {
  initEvents(); updateQualityLabel();
  $("mode").dispatchEvent(new Event("change"));
  try {
    const health = await api("/api/health");
    $("version").textContent = "v" + health.version;
    state.containerized = Boolean(health.containerized);
    const directories = await api("/api/directories");
    const videos = directories.directories.find((entry) => entry.name === "Videos");
    const containerOutput = directories.roots.find((entry) => entry.path === "/output");
    $("output-dir").value = state.containerized && containerOutput ? containerOutput.path
      : videos ? videos.path : directories.current;
  } catch (error) { notify(error.message, true); }
  setBusy(false); renderQueue();
}
initialize();
