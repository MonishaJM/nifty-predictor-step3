// Shared helpers for every page.
const API = location.protocol === "file:" ? "http://127.0.0.1:8000" : "";

async function getJSON(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`${path} returned ${res.status}`);
  return res.json();
}

function showError(el, err) {
  el.innerHTML = `<div class="err" role="alert"><strong>Can't load data.</strong>
    Make sure the backend is running: open a terminal in the <code>backend</code> folder and run
    <code>python -m uvicorn main:app --port 8000</code>, then reload this page.
    <br><small>${String(err.message || err)}</small></div>`;
}

const fmtDate = (iso, opts = { weekday: "short", day: "numeric", month: "short", year: "numeric" }) =>
  new Date(iso + "T00:00:00Z").toLocaleDateString("en-IN", { ...opts, timeZone: "UTC" });

const fmtNum = (v, digits = 2) =>
  Number(v).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits });

const pct = (v, d = 1) => (v * 100).toFixed(d) + "%";

function changeTag(chg) {
  if (Math.abs(chg) < 0.005) return `<span class="chg flat num">unchanged</span>`;
  const up = chg > 0;
  return `<span class="chg ${up ? "up" : "down"} num">${up ? "▲" : "▼"} ${Math.abs(chg).toFixed(2)}%</span>`;
}
