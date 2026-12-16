const frame = $("demo");
let actions = [],
  phase = "Idle",
  begin;
function changePhase(next) {
  phase = next;
  $("mode").textContent = next;
  $("mode").style.color = next === "Recording" ? "#ff868c" : "#71ead3";
  frame.inert = next !== "Recording";
  frame.style.opacity = frame.inert ? 0.55 : 1;
  $("start").disabled = next !== "Idle";
  $("pause").disabled = !["Recording", "Paused"].includes(next);
  $("pause").textContent = next === "Paused" ? "Resume" : "Pause";
  $("stop").disabled = $("pause").disabled;
  $("discard").disabled = ["Idle", "Saving"].includes(next);
  $("save").disabled =
    next !== "Stopped" || actions.at(-1)?.target !== "assign";
  $("feedback").textContent =
    next === "Stopped" && $("save").disabled
      ? "Incomplete sequence. Discard and finish a new recording with Assign locally."
      : "";
}
function draw() {
  $("events").replaceChildren();
  actions.forEach(({ target, value, ms }, i) => {
    const line = node(
      "li",
      (ms / 1000).toFixed(1) + "s · " + target + " · " + value,
      $("events"),
    );
    line.draggable = phase === "Stopped";
    line.ondragstart = (e) => e.dataTransfer.setData("text/plain", String(i));
    line.ondragover = (e) => e.preventDefault();
    line.ondrop = (e) => {
      e.preventDefault();
      const j = Number(e.dataTransfer.getData("text/plain"));
      if (phase !== "Stopped" || !Number.isInteger(j) || !actions[j]) return;
      const times = actions.map((a) => a.ms);
      actions.splice(i, 0, actions.splice(j, 1)[0]);
      actions.forEach((a, k) => (a.ms = times[k]));
      changePhase("Stopped");
      draw();
    };
  });
  $("events").scrollTop = $("events").scrollHeight;
}
function bindDemo() {
  if (frame.contentDocument.bound) return;
  frame.contentDocument.bound = true;
  const doc = frame.contentDocument;
  for (const id of ["employee", "team", "assign"]) {
    const control = doc.getElementById(id);
    if (!control) continue;
    control[id === "assign" ? "onclickRecorder" : "onchange"] = () =>
      capture(id, control);
    if (id === "assign")
      control.addEventListener("click", control.onclickRecorder);
  }
}
function capture(id, control) {
  if (phase !== "Recording") return;
  actions.push({
    target: id,
    value: id === "assign" ? "click" : control.value,
    ms: Math.floor(performance.now() - begin),
  });
  if (actions.length === 60) changePhase("Stopped");
  draw();
}
frame.onload = bindDemo;
if (frame.contentDocument.getElementById("assign")) bindDemo();
function clearSession() {
  actions = [];
  draw();
  changePhase("Idle");
  const doc = frame.contentDocument;
  doc.querySelectorAll("select").forEach((s) => (s.selectedIndex = 0));
  doc.querySelector("output").textContent = "";
}
$("start").onclick = () => {
  clearSession();
  begin = performance.now();
  changePhase("Recording");
};
$("pause").onclick = () =>
  changePhase(phase === "Recording" ? "Paused" : "Recording");
$("stop").onclick = () => {
  changePhase("Stopped");
  draw();
  if (!$("save").disabled)
    $("feedback").textContent =
      "Drag timeline steps to reorder before generating. Times indicate sequence slots.";
};
$("discard").onclick = clearSession;
$("save").onclick = async () => {
  changePhase("Saving");
  try {
    const saved = await api("recordings", { actions });
    clearSession();
    await refresh();
    $("feedback").textContent =
      "Saved " +
      saved.workflow +
      ". Review the steps in the library below to approve replay.";
  } catch (e) {
    changePhase("Stopped");
    $("feedback").textContent = e.message;
  }
};
changePhase("Idle");
$("draft").onclick = async () => {
  if (phase !== "Idle") {
    $("hint").textContent = "Save or discard the current draft first.";
    return;
  }
  changePhase("Planning");
  try {
    actions = (await api("draft", { instruction: $("instruction").value }))
      .actions;
    changePhase("Stopped");
    draw();
    $("hint").textContent =
      "Review the proposed steps above. Drafts use zero timestamps.";
  } catch (e) {
    changePhase("Idle");
    $("hint").textContent = e.message;
  }
};
$("patterns").ontoggle = async () => {
  if (!$("patterns").open) return;
  const box = $("matches");
  box.replaceChildren();
  try {
    const groups = await api("patterns");
    if (!groups.length)
      node(
        "p",
        "Save two workflows with the same action sequence to compare their inputs.",
        box,
      );
    groups.forEach((g) =>
      node(
        "p",
        g.examples +
          " examples · " +
          g.sequence +
          " · Varying steps: " +
          (g.variables.join(", ") || "none"),
        box,
      ),
    );
  } catch (e) {
    box.textContent = e.message;
  }
};
