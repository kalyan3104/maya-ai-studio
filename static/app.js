const $ = (id) => document.getElementById(id),
  video = document.querySelector("video");
let gpu = false,
  current = null;
let mode = "local",
  art = "star",
  custom = "",
  ai = false,
  busy = false;
let historyList = JSON.parse(localStorage.getItem("movies") || "[]");
function update() {
  const local = mode === "local",
    wide = $("ratio").value === "16:9";
  for (const id of ["local", "time", "sound"]) $(id).hidden = !local;
  $("seconds").disabled = !local;
  $("cloud").hidden = local;
  $("images").hidden = mode === "text";
  $("frame").hidden = mode === "text";
  $("empty").hidden = mode !== "text";
  $("frame").style.aspectRatio = wide ? "16/9" : "9/16";
  $("frame").style.width = wide ? "100%" : "min(100%,300px)";
  $("poster").src =
    art === "custom"
      ? custom
      : document.querySelector("[data-a=" + art + "] img").src;
  $("sub").textContent =
    local && $("captions").checked ? $("scriptText").value : "";
  $("meta").textContent =
    $("ratio").value + (local ? " · " + $("seconds").value + "s" : "");
  $("title").textContent = "Preview";
  $("status").textContent = local
    ? "Still preview · Camera motion appears in export"
    : "Gemini Omni Flash";
  const wan = $("provider").value === "wan";
  $("seedLabel").hidden = $("seed").disabled = local || !wan;
  $("go").textContent = local
    ? "Render MP4"
    : wan
      ? "Generate locally"
      : "Generate with Gemini";
  $("go").disabled = busy || (!local && !(wan ? gpu : ai));
  $("notice").textContent = wan
    ? gpu
      ? "Wan paths configured. Local video is silent, about 5 seconds."
      : "Set WAN_DIR, WAN_WEIGHTS and WAN_PYTHON on the server. GPU required."
    : ai
      ? "Google receives your prompt and reference. Charges may apply."
      : "Set GEMINI_API_KEY on the server to enable cloud generation.";
  if (!local)
    $("status").textContent = wan ? "Local GPU · Wan 2.2" : "Cloud · Gemini";
  $("add").hidden = true;
  $("download").hidden = video.hidden = true;
  video.pause();
  $("error").textContent = "";
  for (const b of document.querySelectorAll("[data-m]"))
    b.classList.toggle("on", b.dataset.m === mode);
  for (const b of document.querySelectorAll("#art button"))
    b.classList.toggle("on", (b.dataset.a || "custom") === art);
}
document.querySelectorAll("[data-m]").forEach(
  (b) =>
    (b.onclick = () => {
      mode = b.dataset.m;
      update();
    }),
);
document.querySelectorAll("[data-a]").forEach(
  (b) =>
    (b.onclick = () => {
      art = b.dataset.a;
      update();
    }),
);
$("upload").onclick = () => $("file").click();
$("file").onchange = () => {
  let f = $("file").files[0];
  if (!f) return;
  if (custom) URL.revokeObjectURL(custom);
  custom = URL.createObjectURL(f);
  art = "custom";
  update();
};
$("form").oninput = update;
function show(entry) {
  current = entry;
  $("add").hidden = false;
  $("frame").hidden = $("empty").hidden = true;
  $("title").textContent = "Export";
  $("meta").textContent = entry.label;
  $("status").textContent = "Ready";
  video.hidden = $("download").hidden = false;
  video.src = $("download").href = entry.url;
  $("historyBox").close();
  $("preview").scrollIntoView({ block: "nearest" });
}
$("library").onclick = () => {
  $("items").textContent = historyList.length
    ? ""
    : "Your rendered videos will appear here.";
  historyList.forEach((e) => {
    const b = document.createElement("button");
    b.textContent = e.label;
    b.onclick = () => show(e);
    $("items").append(b);
  });
  $("historyBox").showModal();
};
$("close").onclick = () => $("historyBox").close();
$("form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  const options = {
    mode,
    provider: $("provider").value,
    seed: Number($("seed").value),
    art,
    seconds: Number($("seconds").value),
    text: $("scriptText").value,
    prompt: $("promptText").value,
  };
  for (let id of ["ratio", "voice", "motion"]) options[id] = $(id).value;
  for (let id of ["music", "captions"]) options[id] = $(id).checked;
  if (mode !== "local") {
    if (!options.prompt.trim()) {
      $("error").textContent = "Add a prompt first.";
      return;
    }
    if (
      options.provider === "gemini" &&
      !confirm(
        "Send this prompt" +
          (mode === "image" ? " and image" : "") +
          " to Google for a potentially billable video generation?",
      )
    )
      return;
    options.consent = options.provider === "gemini";
  }
  const body = new FormData();
  body.append("options", JSON.stringify(options));
  if (art === "custom" && mode !== "text")
    body.append("image", $("file").files[0]);
  busy = true;
  update();
  $("go").textContent = "Rendering…";
  document
    .querySelectorAll(
      "form input,form textarea,form select,form button,nav button",
    )
    .forEach((el) => (el.disabled = true));
  try {
    let r = await fetch("/render", {
      method: "POST",
      headers: { "X-Studio": "1" },
      body,
    });
    if (r.status === 413) throw Error("Choose an image under 15 MB.");
    let result = await r.json();
    if (!r.ok) throw Error(result.error);
    let entry = {
      url: result.url,
      duration: result.duration,
      label: options.ratio + " · " + new Date().toLocaleString(),
    };
    historyList.unshift(entry);
    localStorage.setItem("movies", JSON.stringify(historyList));
    show(entry);
  } catch (err) {
    $("error").textContent = err.message;
  } finally {
    busy = false;
    document
      .querySelectorAll(
        "form input,form textarea,form select,form button,nav button",
      )
      .forEach((el) => (el.disabled = false));
    $("seconds").disabled = mode !== "local";
    $("seed").disabled = mode === "local" || $("provider").value !== "wan";
    $("go").textContent =
      mode === "local"
        ? "Render MP4"
        : $("provider").value === "wan"
          ? "Generate locally"
          : "Generate with Gemini";
  }
};
update();
fetch("/config")
  .then((r) => r.json())
  .then((r) => {
    ai = r.ai;
    gpu = r.wan;
    if (ai && !gpu) $("provider").value = "gemini";
    if (!busy && video.hidden) update();
  });
let clips = JSON.parse(localStorage.getItem("maya-timeline") || "[]");
function saveTimeline() {
  localStorage.setItem("maya-timeline", JSON.stringify(clips));
  const seconds = clips.reduce((n, c) => n + c.end - c.start, 0);
  $("length").textContent =
    clips.length + " clips · " + seconds.toFixed(1) + "s · " + $("ratio").value;
  $("join").disabled =
    !clips.length ||
    clips.some(
      (c) => c.start < 0 || c.end > c.duration || c.end - c.start < 0.2,
    );
}
function drawTimeline() {
  const track = $("track");
  track.textContent = clips.length
    ? ""
    : "Render a clip or open My exports, then add it here.";
  clips.forEach((clip, i) => {
    const card = document.createElement("div");
    card.className = "clip";
    card.innerHTML =
      '<video muted playsinline preload="auto"></video><div class="row"><label>In (s)<input type="number" min="0" step=".01"></label><label>Out (s)<input type="number" min="0" step=".01"></label></div><br><div class="tools"><button title="Move earlier">←</button><button title="Play trim">▶</button><button title="Move later">→</button><button title="Remove">×</button></div>';
    const player = card.querySelector("video");
    player.src = "/media/" + clip.id;
    const [left, play, right, remove] = card.querySelectorAll("button");
    player.onloadedmetadata = () => (player.currentTime = clip.start);
    player.ontimeupdate = () => {
      if (player.currentTime >= clip.end) player.pause();
    };
    player.onpause = () => (play.textContent = "▶");
    play.onclick = () => {
      if (!player.paused) return player.pause();
      player.currentTime = clip.start;
      player.play();
      play.textContent = "Ⅱ";
    };
    card.querySelectorAll("input").forEach((input, k) => {
      const key = k ? "end" : "start";
      input.value = clip[key];
      input.max = clip.duration;
      input.oninput = () => {
        clip[key] = Number(input.value);
        player.currentTime = clip[key];
        saveTimeline();
      };
    });
    left.disabled = !i;
    right.disabled = i === clips.length - 1;
    function move(to) {
      clips.splice(i, 1);
      if (to >= 0) clips.splice(to, 0, clip);
      drawTimeline();
    }
    left.onclick = () => move(i - 1);
    right.onclick = () => move(i + 1);
    remove.onclick = () => move(-1);
    track.append(card);
  });
  saveTimeline();
}
$("ratio").addEventListener("change", saveTimeline);
$("add").onclick = () => {
  let duration = Math.floor((current.duration || video.duration) * 100) / 100;
  if (!duration || clips.length >= 12) {
    $("status").textContent =
      clips.length >= 12 ? "12 clip limit" : "Wait for the clip to load";
    return;
  }
  clips.push({
    id: current.url.split("/").pop(),
    start: 0,
    end: duration,
    duration,
  });
  drawTimeline();
  $("timeline").scrollIntoView({ block: "nearest" });
  $("track").scrollLeft = $("track").scrollWidth;
};
$("join").onclick = async () => {
  if (busy) return;
  busy = true;
  $("join").disabled = true;
  $("joinError").textContent = "";
  $("join").textContent = "Exporting…";
  const ratio = $("ratio").value;
  try {
    const response = await fetch("/timeline", {
      method: "POST",
      headers: { "X-Studio": "1", "Content-Type": "application/json" },
      body: JSON.stringify({
        clips,
        ratio,
        quality: Number($("quality").value),
      }),
    });
    const data = await response.json();
    if (!response.ok) throw Error(data.error);
    const entry = {
      ...data,
      label: "Timeline · " + ratio + " · " + new Date().toLocaleString(),
    };
    historyList.unshift(entry);
    localStorage.setItem("movies", JSON.stringify(historyList));
    show(entry);
  } catch (e) {
    $("joinError").textContent = e.message;
  } finally {
    busy = false;
    $("join").textContent = "Export timeline";
    saveTimeline();
    $("go").disabled =
      mode !== "local" && !($("provider").value === "wan" ? gpu : ai);
  }
};
drawTimeline();
