const $ = (id) => document.getElementById(id),
  video = document.querySelector("video");
const names = ["Narrator", "Tenali", "Purple", "Green", "Wife"];
const shots = [
  "Sneak in",
  "Hide",
  "Explain",
  "Talk at home",
  "Closed chest",
  "Open chest",
  "Drop stones",
  "Splash",
  "By the well",
  "Make a plan",
  "Lift water",
  "Water garden",
  "Tired",
  "Keep pulling",
  "Find chest",
  "Surprise",
  "Garden",
  "Joke",
  "Refuse",
  "Run away",
];
for (const [id, items] of [
  ["voice", names],
  ["shot", shots],
])
  items.forEach((name, i) => $(id).add(new Option(name, i)));
let project,
  index = 0,
  running = false;
const key = "maya-director-v3";
function position(el, n) {
  el.style.backgroundPosition =
    (n % 5) * 25 + "% " + (Math.floor(n / 5) * 100) / 3 + "%";
}
function store() {
  localStorage.setItem(key, JSON.stringify(project));
  if (!running)
    $("state").textContent = "Draft saved on this device · 720 × 1280";
}
function preview() {
  let row = project.rows[index];
  video.pause();
  video.hidden = $("downloads").hidden = true;
  $("still").hidden = false;
  $("sceneName").textContent =
    "Scene " + (index + 1) + " of " + project.rows.length;
  position($("still"), row.shot);
  $("subtitle").textContent = project.subs ? row.line : "";
  const list = $("list");
  let scroll = list.scrollTop,
    side = list.scrollLeft;
  list.replaceChildren();
  project.rows.forEach((r, i) => {
    const b = document.createElement("button");
    b.innerHTML = '<div class="scene"></div><span><small></small></span>';
    position(b.firstChild, r.shot);
    b.lastChild.firstChild.textContent = i + 1 + " · " + names[r.voice];
    b.lastChild.append(r.line || "New scene");
    if (i === index) b.className = "active";
    b.onclick = () => {
      index = i;
      draw();
    };
    list.append(b);
  });
  list.scrollTop = scroll;
  list.scrollLeft = side;
  store();
}
function draw() {
  const row = project.rows[index];
  for (const k of ["title", "language", "seconds"]) $(k).value = project[k];
  for (const k of ["music", "subs"]) $(k).checked = project[k];
  $("voice").value = row.voice;
  $("shot").value = row.shot;
  $("dialogue").value = row.line;
  $("before").disabled = !index;
  $("after").disabled = index === project.rows.length - 1;
  $("remove").disabled = project.rows.length === 1;
  $("add").disabled = project.rows.length >= 32;
  preview();
  const list = $("list"),
    b = list.children[index];
  if (list.scrollHeight > list.clientHeight)
    list.scrollTop = b.offsetTop - list.children[0].offsetTop - 100;
  else list.scrollLeft = b.offsetLeft - list.children[0].offsetLeft - 40;
}
for (const el of document.querySelectorAll(
  "section input,section textarea,section select",
))
  el.oninput = () => {
    for (const k of ["music", "subs"]) project[k] = $(k).checked;
    for (const k of ["title", "language", "seconds"]) project[k] = $(k).value;
    project.rows[index] = {
      line: $("dialogue").value,
      voice: +$("voice").value,
      shot: +$("shot").value,
    };
    preview();
  };
function shift(delta) {
  const r = project.rows.splice(index, 1)[0];
  index += delta;
  project.rows.splice(index, 0, r);
  draw();
}
$("before").onclick = () => shift(-1);
$("after").onclick = () => shift(1);
$("add").onclick = () => {
  const r = project.rows[index];
  project.rows.splice(++index, 0, { ...r, line: "" });
  draw();
  $("dialogue").focus();
};
$("remove").onclick = () => {
  project.rows.splice(index, 1);
  index = Math.max(0, index - 1);
  draw();
};
$("importer").onclick = () => {
  $("panel").showModal();
};
$("cancel").onclick = () => $("panel").close();
$("split").onclick = () => {
  const rows = $("script")
    .value.split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean)
    .map((s) => {
      const i = names.findIndex((name) =>
        s.toLowerCase().startsWith(name.toLowerCase() + ":"),
      );
      return {
        line: i < 0 ? s : s.slice(s.indexOf(":") + 1).trim(),
        voice: Math.max(i, 0),
        shot: [2, 3, 8, 9, 3][Math.max(i, 0)],
      };
    });
  if (
    !rows.length ||
    rows.length > 32 ||
    rows.some((r) => !r.line || r.line.length > 95)
  ) {
    $("warning").textContent = "Check the line count and length.";
    return;
  }
  project.rows = rows;
  project.seconds = 0;
  index = 0;
  draw();
  $("panel").close();
};
$("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [project.rows.map((r) => names[r.voice] + ": " + r.line).join("\n")],
      { type: "text/plain;charset=utf-8" },
    ),
  );
  a.download = "Maya-script.txt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
};
function freeze(active) {
  running = active;
  document.querySelector("section").inert = active;
  document.querySelector("aside").inert = active;
  $("render").textContent = active ? "Rendering…" : "Render story";
}
async function poll(job) {
  freeze(true);
  try {
    while (true) {
      const response = await fetch("/story/" + job);
      if (!response.ok)
        throw Error("Render unavailable. Check the server and retry.");
      const r = await response.json();
      if (r.error) throw Error(r.error);
      if (r.url) {
        const entries = JSON.parse(localStorage.getItem("movies") || "[]");
        entries.unshift({
          ...r,
          label: "Story · " + r.duration + "s · " + new Date().toLocaleString(),
        });
        localStorage.setItem("movies", JSON.stringify(entries));
        video.src = $("movie").href = r.url;
        $("srt").href = r.srt;
        $("still").hidden = true;
        video.hidden = $("downloads").hidden = false;
        $("sceneName").textContent = "Finished story";
        $("state").textContent = "Ready · " + r.duration + " seconds";
        video.scrollIntoView({ block: "nearest" });
        break;
      }
      $("state").textContent = r.progress
        ? "Animating · " + r.progress + "%"
        : "Preparing voices…";
      await new Promise((resolve) => setTimeout(resolve, 900));
    }
  } catch (err) {
    $("state").textContent = err.message;
  } finally {
    localStorage.removeItem("maya-job");
    freeze(false);
  }
}
$("render").onclick = async () => {
  if (running) return;
  freeze(true);
  try {
    const res = await fetch("/story", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Studio": "1" },
      body: JSON.stringify(project),
    });
    const r = await res.json();
    if (!res.ok) throw Error(r.error);
    localStorage.setItem("maya-job", r.job);
    await poll(r.job);
  } catch (err) {
    freeze(false);
    $("state").textContent = err.message;
  }
};
async function example() {
  project = {
    title: "తెనాలి రామకృష్ణుడు • ఇద్దరు దొంగలు",
    language: "te",
    subs: true,
    music: true,
    seconds: 60,
    rows: await (await fetch("/static/story.json")).json(),
  };
  index = 0;
  draw();
}
$("reset").onclick = () => {
  if (confirm("Replace this draft with the Telugu example?")) example();
};
async function load() {
  project = JSON.parse(localStorage.getItem(key) || "null");
  if (project) draw();
  else await example();
  const job = localStorage.getItem("maya-job");
  if (job) poll(job);
}
load();
