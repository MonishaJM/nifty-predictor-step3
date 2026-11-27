function renderForecast(p) {
  const cls = p.call === "UP" ? "up" : p.call === "DOWN" ? "down" : "";
  const callText = p.call === "UP" ? "Up" : p.call === "DOWN" ? "Down" : "No call";
  const lean = p.lean === "UP" ? "up" : "down";
  const sub = p.confident
    ? `The model puts the chance of a higher close at <strong>${pct(p.p_up)}</strong>, well ${p.lean === "UP" ? "above" : "below"} the usual ${pct(p.threshold)}.`
    : `The chance of a higher close is <strong>${pct(p.p_up)}</strong>, too close to the usual ${pct(p.threshold)} to call. The slight lean is ${lean}.`;

  const lo = (p.threshold - p.cutoff) * 100, hi = (p.threshold + p.cutoff) * 100;
  const clamp = (x) => Math.max(0, Math.min(100, x));

  document.getElementById("forecast").innerHTML = `
    <h2>Next session prediction</h2>
    <p class="fc-target">${fmtDate(p.target_date)}</p>
    <p class="fc-call ${cls}">${callText}</p>
    <p class="fc-sub">${sub}</p>
    <div class="scale" role="img"
         aria-label="Probability of a higher close is ${pct(p.p_up)}. Base rate ${pct(p.threshold)}. No-call zone from ${lo.toFixed(0)}% to ${hi.toFixed(0)}%.">
      <div class="track">
        <div class="z-down" style="width:${lo}%"></div>
        <div class="z-none" style="width:${hi - lo}%"></div>
        <div class="z-up" style="width:${100 - hi}%"></div>
      </div>
      <div class="base" style="left:${p.threshold * 100}%"></div>
      <div class="marker" id="marker" style="left:${p.threshold * 100}%"><b class="num">${pct(p.p_up)}</b><i></i></div>
    </div>
    <div class="scale-key num"><span>0%</span><span>chance of a higher close</span><span>100%</span></div>
    <ul class="scale-legend">
      <li style="--c:var(--down-tint)">Calls DOWN</li>
      <li style="--c:var(--line)">No call</li>
      <li style="--c:var(--up-tint)">Calls UP</li>
      <li style="--c:var(--muted)">Usual up-rate</li>
    </ul>
    <p class="fc-asof">Based on market closes as of ${fmtDate(p.as_of)}. Predicts the close on the target date versus the previous close.</p>`;

  // one orchestrated moment: the marker slides from the base rate to today's value
  requestAnimationFrame(() => requestAnimationFrame(() => {
    document.getElementById("marker").style.left = clamp(p.p_up * 100) + "%";
  }));
}

function renderSnapshot(s) {
  const rows = s.items.map((it, i) => {
    const isLead = i === 0;
    const digits = it.name === "NIFTY 50" ? 2 : 2;
    const unit = it.name === "US 10Y yield" ? "%" : "";
    return `<div class="snap-row ${isLead ? "lead" : ""}">
      <span class="snap-name">${it.name}</span>
      <span class="snap-val num">${fmtNum(it.value, digits)}${unit}${changeTag(it.change_pct)}</span>
    </div>`;
  }).join("");
  document.getElementById("snapGrid").innerHTML = rows;
  document.getElementById("snapNote").textContent =
    `Closes as of ${fmtDate(s.as_of)}. ${s.note}`;
}

function renderRecord(a) {
  const y = a.by_year[a.by_year.length - 1];
  document.getElementById("record").innerHTML = `
    <p><strong>Track record:</strong> on ${a.all_days.n.toLocaleString("en-IN")} past sessions the model called the direction correctly
    <strong>${pct(a.all_days.accuracy)}</strong> of the time, against ${pct(a.all_days.always_up_baseline)} for always guessing "up".
    On the half of sessions where it makes a call, it was right <strong>${pct(a.confident_days.accuracy)}</strong> of the time.</p>
    <p>Accuracy on called sessions has been lower recently: ${pct(y.accuracy_confident)} in ${y.year}.
    Every past prediction was made using only data available at the time.</p>`;
}

(async () => {
  const [fc, snap, acc] = await Promise.allSettled([
    getJSON("/api/prediction/latest"), getJSON("/api/snapshot"), getJSON("/api/accuracy"),
  ]);
  if (fc.status === "fulfilled") renderForecast(fc.value); else showError(document.getElementById("forecast"), fc.reason);
  if (snap.status === "fulfilled") renderSnapshot(snap.value); else showError(document.getElementById("snapGrid"), snap.reason);
  if (acc.status === "fulfilled") renderRecord(acc.value);
})();
