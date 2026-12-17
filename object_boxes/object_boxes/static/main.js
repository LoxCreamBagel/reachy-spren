const $ = (id) => document.getElementById(id);
const img = $("stream"), slider = $("thr");
let streaming = false, dragging = false;

async function poll() {
  try {
    const s = await (await fetch("/api/state")).json();
    $("status").textContent = s.status;
    $("status").classList.toggle("ok", s.status === "running");

    if (s.status === "running" && !streaming) {
      streaming = true;
      img.src = "/stream";
      img.hidden = false;
      $("placeholder").hidden = true;
    }
    if (s.threshold != null && !dragging) {
      slider.disabled = false;
      slider.value = s.threshold;
      $("thr-value").textContent = Number(s.threshold).toFixed(2);
    }
    const list = $("list");
    list.replaceChildren(
      ...s.detections.map((d) => {
        const li = document.createElement("li");
        const name = document.createElement("span");
        name.textContent = d.label;
        const score = document.createElement("span");
        score.textContent = Math.round(d.score * 100) + "%";
        li.append(name, score);
        return li;
      })
    );
    $("count").textContent = s.detections.length ? `(${s.detections.length})` : "";
    $("fps").textContent = s.fps ? `${s.fps} detections/s` : "";
  } catch {
    $("status").textContent = "app not reachable";
    $("status").classList.remove("ok");
  }
}

slider.addEventListener("input", () => {
  dragging = true;
  $("thr-value").textContent = Number(slider.value).toFixed(2);
});
slider.addEventListener("change", async () => {
  await fetch("/api/threshold", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ threshold: Number(slider.value) }),
  });
  dragging = false;
});

setInterval(poll, 500);
poll();
