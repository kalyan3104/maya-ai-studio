const $ = (id) => document.getElementById(id),
  video = document.querySelector("video");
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
  $("go").textContent = local ? "✦   Render MP4" : "✦   Generate with Gemini";
  $("go").disabled = busy || (!local && !ai);
  $("notice").textContent = ai
    ? "Google receives the prompt and any selected reference. Charges may apply."
    : "Set GEMINI_API_KEY on the server and restart to enable cloud video. Motion mode works offline.";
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
      !confirm(
        "Send this prompt" +
          (mode === "image" ? " and image" : "") +
          " to Google for a potentially billable video generation?",
      )
    )
      return;
    options.consent = true;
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
    $("go").textContent =
      mode === "local" ? "✦   Render MP4" : "✦   Generate with Gemini";
  }
};
update();
fetch("/config")
  .then((r) => r.json())
  .then((r) => {
    ai = r.ai;
    if (!busy && video.hidden) update();
  });
