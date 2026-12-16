// SA-TV stats: free Cloudflare Worker + D1 database.
// - the app sends an anonymous "ping" (random id, app version, phone/tv) every ~5 minutes while it is in use
// - Cloudflare adds the country / city of the connection (we never store the IP address)
// - YOU open  https://<your-worker>.workers.dev/dash?key=<DASH_KEY>  to see the dashboard
//
// Needs: a D1 database bound as DB, a secret DASH_KEY (long random text), optional variable GITHUB_REPO = owner/repo

const ONLINE_MS = 8 * 60 * 1000;   // "online now" = pinged in the last 8 minutes
const WRITE_GAP_MS = 4 * 60 * 1000; // one database write per device per 4 minutes at most
const DAY = 86400000;
let ready = false;

async function init(env) {
  if (ready) return;
  await env.DB.batch([
    env.DB.prepare("CREATE TABLE IF NOT EXISTS devices (id TEXT PRIMARY KEY, first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, country TEXT, region TEXT, city TEXT, version TEXT, platform TEXT)"),
    env.DB.prepare("CREATE INDEX IF NOT EXISTS idx_devices_last ON devices(last_seen)"),
  ]);
  ready = true;
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store" },
  });
}

function same(a, b) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

function authed(url, env) {
  const key = env.DASH_KEY || "";
  return key.length >= 12 && same(url.searchParams.get("key") || "", key);
}

async function ping(request, env) {
  if (Number(request.headers.get("content-length") || 0) > 2000) return new Response("too big", { status: 413 });
  let b;
  try { b = await request.json(); } catch (e) { return new Response("bad", { status: 400 }); }
  const id = String((b && b.id) || "");
  if (!/^[A-Za-z0-9-]{8,64}$/.test(id)) return new Response("bad id", { status: 400 });
  const version = String(b.v || "").slice(0, 20);
  const platform = b.p === "tv" ? "tv" : "phone";
  const cf = request.cf || {};
  const country = String(cf.country || "??").slice(0, 2);
  const region = String(cf.region || "").slice(0, 60);
  const city = String(cf.city || "").slice(0, 60);
  const now = Date.now();
  await init(env);
  await env.DB.prepare(
    "INSERT INTO devices (id, first_seen, last_seen, country, region, city, version, platform) VALUES (?1, ?2, ?2, ?3, ?4, ?5, ?6, ?7) " +
    "ON CONFLICT(id) DO UPDATE SET last_seen = ?2, country = ?3, region = ?4, city = ?5, version = ?6, platform = ?7 WHERE last_seen < ?2 - " + WRITE_GAP_MS
  ).bind(id, now, country, region, city, version, platform).run();
  if (Math.random() < 0.01) { // forget devices not seen for 90 days
    await env.DB.prepare("DELETE FROM devices WHERE last_seen < ?1").bind(now - 90 * DAY).run();
  }
  return new Response("ok");
}

// the big numbers are cached for 10 minutes so the free database allowance is never used up by refreshing
async function heavy(env, now) {
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const ck = new Request("https://satv-stats.internal/heavy");
  if (cache) {
    const hit = await cache.match(ck);
    if (hit) return await hit.json();
  }
  const counts = await env.DB.prepare(
    "SELECT COUNT(*) AS total, SUM(last_seen > ?1) AS d1, SUM(last_seen > ?2) AS d7, SUM(last_seen > ?3) AS d30 FROM devices"
  ).bind(now - DAY, now - 7 * DAY, now - 30 * DAY).first();
  const groups = await env.DB.prepare(
    "SELECT country, city, version, platform, COUNT(*) AS n FROM devices WHERE last_seen > ?1 GROUP BY country, city, version, platform ORDER BY n DESC LIMIT 2000"
  ).bind(now - 30 * DAY).all();
  const data = {
    counts: { total: counts.total || 0, d1: counts.d1 || 0, d7: counts.d7 || 0, d30: counts.d30 || 0 },
    month: groups.results || [],
    cachedAt: now,
  };
  if (cache) {
    await cache.put(ck, new Response(JSON.stringify(data), { headers: { "cache-control": "max-age=600" } }));
  }
  return data;
}

async function stats(url, env) {
  if (!authed(url, env)) return json({ error: "wrong key" }, 401);
  await init(env);
  const now = Date.now();
  const online = await env.DB.prepare(
    "SELECT country, city, platform, COUNT(*) AS n FROM devices WHERE last_seen > ?1 GROUP BY country, city, platform"
  ).bind(now - ONLINE_MS).all();
  const h = await heavy(env, now);
  return json({ now, online: online.results || [], ...h });
}

function page(repo) {
  return PAGE.replace("__REPO__", JSON.stringify(repo));
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/ping" && request.method === "POST") return await ping(request, env);
      if (url.pathname === "/api/stats") return await stats(url, env);
      if (url.pathname === "/dash") {
        if (!authed(url, env)) return new Response("Wrong or missing key. Open /dash?key=YOUR_DASH_KEY", { status: 401 });
        const repo = /^[\w.-]+\/[\w.-]+$/.test(env.GITHUB_REPO || "") ? env.GITHUB_REPO : "";
        return new Response(page(repo), { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
      }
    } catch (e) {
      return new Response("error: " + (e && e.message ? e.message : e), { status: 500 });
    }
    return new Response("SA-TV stats is running", { status: 200 });
  },
};

const PAGE = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>SA-TV dashboard</title>
<style>
:root{--bg:#0f1720;--card:#18222e;--line:#263444;--tx:#e8eef5;--mu:#8fa1b3;--ac:#13c5d4}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.4 system-ui,sans-serif;padding:14px;max-width:920px;margin:auto}
h1{font-size:20px;margin:6px 0 2px}.sub{color:var(--mu);font-size:12px;margin-bottom:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
.big{font-size:28px;font-weight:700;color:var(--ac)}.lbl{color:var(--mu);font-size:12px}
.sec{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:14px}
.sec h2{font-size:15px;margin:0 0 8px}.row{display:flex;align-items:center;gap:8px;margin:5px 0;font-size:14px}
.row .nm{flex:0 0 46%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.row .n{flex:0 0 40px;text-align:right;color:var(--mu)}
.bar{flex:1;height:8px;background:var(--line);border-radius:4px;overflow:hidden}.bar span{display:block;height:100%;background:var(--ac)}
.err{color:#ff8a8a}.note{color:var(--mu);font-size:12px;margin-top:8px}
</style></head><body>
<h1>SA-TV dashboard</h1><div class="sub" id="upd">loading...</div>
<div class="grid">
<div class="card"><div class="big" id="online">-</div><div class="lbl">Online now</div></div>
<div class="card"><div class="big" id="d1">-</div><div class="lbl">Active 24 hours</div></div>
<div class="card"><div class="big" id="d7">-</div><div class="lbl">Active 7 days</div></div>
<div class="card"><div class="big" id="d30">-</div><div class="lbl">Active 30 days</div></div>
<div class="card"><div class="big" id="total">-</div><div class="lbl">Total users (allowed stats)</div></div>
<div class="card"><div class="big" id="dl">-</div><div class="lbl">APK downloads</div></div>
</div>
<div class="sec"><h2>Online now: country</h2><div id="oc"></div></div>
<div class="sec"><h2>Online now: city</h2><div id="oci"></div></div>
<div class="sec"><h2>Users (30 days): country</h2><div id="mc"></div></div>
<div class="sec"><h2>Users (30 days): city</h2><div id="mci"></div></div>
<div class="sec"><h2>App version and device (30 days)</h2><div id="ver"></div></div>
<div class="sec"><h2>Downloads per release</h2><div id="rel"></div><div class="note" id="dlnote"></div></div>
<div class="note">Only people who tapped "Allow" in the app are counted. Location comes from the internet connection (country is reliable, city is approximate).</div>
<script>
var REPO = __REPO__;
var KEY = new URLSearchParams(location.search).get('key') || '';
var names = null;
try { names = new Intl.DisplayNames(['en'], {type: 'region'}); } catch (e) {}
function esc(s){ var d = document.createElement('div'); d.textContent = String(s == null ? '' : s); return d.innerHTML; }
function cname(c){ if (!c || c === '??' || c === 'XX' || c === 'T1') return 'Unknown'; try { return names ? names.of(c) : c; } catch (e) { return c; } }
function flag(c){ if (!/^[A-Z]{2}$/.test(c || '')) return '\\u{1F310}'; return String.fromCodePoint.apply(null, c.split('').map(function(ch){ return 127397 + ch.charCodeAt(0); })); }
function put(id, v){ document.getElementById(id).textContent = v; }
function bars(id, items){
  var el = document.getElementById(id);
  if (!items.length) { el.innerHTML = '<div class="note">No data yet</div>'; return; }
  var max = items[0].n, html = '';
  items.slice(0, 15).forEach(function(it){
    html += '<div class="row"><div class="nm">' + it.label + '</div><div class="bar"><span style="width:' + Math.max(4, Math.round(it.n * 100 / max)) + '%"></span></div><div class="n">' + it.n + '</div></div>';
  });
  el.innerHTML = html;
}
function group(rows, keyFn, labelFn){
  var m = {};
  rows.forEach(function(r){ var k = keyFn(r); if (!m[k]) m[k] = {n: 0, r: r}; m[k].n += r.n; });
  return Object.keys(m).map(function(k){ return {n: m[k].n, label: labelFn(m[k].r)}; }).sort(function(a, b){ return b.n - a.n; });
}
function countryLabel(r){ return flag(r.country) + ' ' + esc(cname(r.country)); }
function cityLabel(r){ return flag(r.country) + ' ' + esc(r.city || 'Unknown city') + ', ' + esc(cname(r.country)); }
async function load(){
  try {
    var res = await fetch('/api/stats?key=' + encodeURIComponent(KEY));
    if (!res.ok) throw new Error(res.status === 401 ? 'Wrong key' : 'Server error ' + res.status);
    var d = await res.json();
    var on = d.online.reduce(function(a, r){ return a + r.n; }, 0);
    put('online', on); put('d1', d.counts.d1); put('d7', d.counts.d7); put('d30', d.counts.d30); put('total', d.counts.total);
    bars('oc', group(d.online, function(r){ return r.country; }, countryLabel));
    bars('oci', group(d.online, function(r){ return r.country + '|' + r.city; }, cityLabel));
    bars('mc', group(d.month, function(r){ return r.country; }, countryLabel));
    bars('mci', group(d.month, function(r){ return r.country + '|' + r.city; }, cityLabel));
    bars('ver', group(d.month, function(r){ return r.version + '|' + r.platform; }, function(r){ return 'v' + esc(r.version || '?') + ' (' + (r.platform === 'tv' ? 'TV' : 'phone') + ')'; }));
    put('upd', 'Updated ' + new Date(d.now).toLocaleTimeString() + ' (big numbers refresh every 10 minutes)');
  } catch (e) {
    document.getElementById('upd').innerHTML = '<span class="err">' + esc(e.message) + '</span>';
  }
}
async function downloads(){
  var el = document.getElementById('rel');
  if (!REPO) { put('dl', '-'); el.innerHTML = '<div class="note">Set the GITHUB_REPO variable (owner/repo) to see downloads.</div>'; return; }
  try {
    var res = await fetch('https://api.github.com/repos/' + REPO + '/releases?per_page=100');
    if (!res.ok) throw new Error('GitHub answered ' + res.status + (res.status === 403 ? ' (too many requests, try later)' : ''));
    var rel = await res.json(), total = 0, items = [];
    rel.forEach(function(r){
      var n = 0;
      (r.assets || []).forEach(function(a){ if (/[.]apk$/i.test(a.name)) n += a.download_count; });
      total += n; items.push({n: n, label: esc(r.tag_name)});
    });
    put('dl', total);
    items.sort(function(a, b){ return b.n - a.n; });
    bars('rel', items);
    document.getElementById('dlnote').textContent = 'Counts every APK download (including repeat downloads and in-app updates), not unique people.';
  } catch (e) {
    put('dl', '-'); el.innerHTML = '<div class="err">' + esc(e.message) + '</div>';
  }
}
load(); downloads();
setInterval(load, 30000);
setInterval(downloads, 300000);
</script></body></html>`;
