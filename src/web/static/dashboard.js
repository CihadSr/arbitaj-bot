// ============================================================
// Arbitaj Bot — Dashboard JS
// ============================================================

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

let lastConfig = null;
let chartSpread = null;
let chartPnl = null;
let currentView = "dashboard";

// ---------- helpers ----------
function fmt(n, d = 4) {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return Number(n).toLocaleString("en-US", {
    minimumFractionDigits: d, maximumFractionDigits: d,
  });
}
function pctClass(v) { return v >= 0 ? "pos" : "neg"; }

function toast(msg, kind = "") {
  const el = $("#toast");
  el.textContent = msg;
  el.className = "toast show " + kind;
  setTimeout(() => el.className = "toast " + kind, 3500);
}

async function api(path, opts = {}) {
  const r = await fetch(path, {
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    ...opts,
  });
  if (r.status === 401) { window.location = "/login"; return null; }
  let body = null;
  try { body = await r.json(); } catch (_) {}
  if (!r.ok) {
    const msg = (body && body.error) || `HTTP ${r.status}`;
    throw new Error(msg);
  }
  return body;
}

// ---------- view routing ----------
$$("#nav button").forEach(b => b.onclick = () => switchView(b.dataset.view));
function switchView(v) {
  currentView = v;
  $$("#nav button").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  $$(".view").forEach(el => el.classList.toggle("active", el.id === `view-${v}`));
  const titles = {
    dashboard: ["Dashboard", "Bot durumu ve canlı arbitraj farkı"],
    trades: ["İşlemler", "Tüm trade geçmişi"],
    settings: ["Ayarlar", "Bot davranışı, borsalar, bildirim, panel"],
    logs: ["Loglar", "Canlı log akışı"],
  };
  $("#page-title").textContent = titles[v][0];
  $("#page-sub").textContent = titles[v][1];
  if (v === "trades") loadTrades();
  if (v === "settings") { fillSettings(lastConfig); loadAutostart(); }
  if (v === "logs") loadLogs();
  // Mobile: menüyü kapat
  closeSidebar();
}

// ---------- mobile sidebar ----------
const sidebar = $("#sidebar");
const backdrop = $("#sidebar-backdrop");
function openSidebar() { sidebar.classList.add("open"); backdrop.classList.add("show"); }
function closeSidebar() { sidebar.classList.remove("open"); backdrop.classList.remove("show"); }
$("#menu-toggle")?.addEventListener("click", () => {
  sidebar.classList.contains("open") ? closeSidebar() : openSidebar();
});
backdrop?.addEventListener("click", closeSidebar);

// ---------- charts ----------
const chartCommon = {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  plugins: { legend: { labels: { color: "#9aa3b2", font: { size: 11 } } } },
  scales: {
    x: { ticks: { color: "#6b7385", font: { size: 10 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 6 }, grid: { color: "#1a1f2c" } },
    y: { ticks: { color: "#6b7385", font: { size: 10 } }, grid: { color: "#1a1f2c" } },
  },
};

function initCharts() {
  chartSpread = new Chart($("#chart-spread"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Top spread %", data: [], borderColor: "#5b8def", backgroundColor: "rgba(91,141,239,0.15)", borderWidth: 1.5, fill: true, tension: 0.2, pointRadius: 0 },
        { label: "Sim spread %", data: [], borderColor: "#8b5cf6", borderWidth: 1.5, fill: false, tension: 0.2, pointRadius: 0, borderDash: [4, 3] },
      ],
    },
    options: chartCommon,
  });
  chartPnl = new Chart($("#chart-pnl"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Kümülatif PnL (USDT)", data: [], borderColor: "#22c55e", backgroundColor: "rgba(34,197,94,0.15)", borderWidth: 1.5, fill: true, tension: 0.2, pointRadius: 0 },
      ],
    },
    options: chartCommon,
  });
}

// ---------- dashboard refresh ----------
async function refreshStatus() {
  let s;
  try { s = await api("/api/status"); } catch (e) { return; }
  if (!s) return;
  lastConfig = s.config;

  const running = s.running;
  const paused = s.state.paused_reason;
  const pill = $("#status-pill");
  if (running) { pill.textContent = "ÇALIŞIYOR"; pill.className = "status-pill ok"; }
  else if (paused) { pill.textContent = "PAUSE"; pill.className = "status-pill err"; }
  else { pill.textContent = "DURDU"; pill.className = "status-pill off"; }

  $("#paper-pill").style.display = s.config?.trading?.paper_trading ? "inline-flex" : "none";

  // Bot su an ne yapiyor? (durum seridi)
  const reason = s.engine?.status_reason || "—";
  $("#status-reason").textContent = reason;
  const dot = $("#status-dot");
  if (paused) dot.style.color = "var(--err)", dot.style.background = "var(--err)";
  else if (running) dot.style.color = "var(--ok)", dot.style.background = "var(--ok)";
  else dot.style.color = "var(--text-faint)", dot.style.background = "var(--text-faint)";

  const banner = $("#paused-banner");
  if (paused) {
    banner.style.display = "flex";
    $("#paused-banner-text").innerHTML = `<b>Pause sebebi:</b> ${escape(paused)}`;
  } else {
    banner.style.display = "none";
  }

  // KPIs
  $("#kpi-pnl").innerHTML = `<span class="${pctClass(s.totals.pnl_usdt)}">${fmt(s.totals.pnl_usdt)}</span> USDT`;
  $("#kpi-pnl-sub").textContent = "son trade: " + (s.state.last_trade_at || "—");
  $("#kpi-today").textContent = s.totals.today_count ?? "—";
  $("#kpi-today-sub").textContent = "limit " + (s.config?.risk?.max_trades_per_day ?? "—");
  const topPct = s.engine?.last_top_spread_pct ?? 0;
  $("#kpi-spread").innerHTML = `<span class="${topPct >= (s.config?.trading?.min_spread_pct ?? 0) ? 'pos' : ''}">${fmt(topPct, 3)}%</span>`;
  $("#kpi-spread-sub").textContent = "eşik " + fmt(s.config?.trading?.min_spread_pct ?? 0, 2) + "%";
  $("#kpi-sim").innerHTML = `${fmt(s.engine?.last_sim_spread_pct ?? 0, 3)}%`;
  $("#kpi-sim-sub").textContent = "tolerans " + fmt(s.config?.trading?.slippage_tolerance_pct ?? 0, 2) + "%";

  // Performans ozeti
  const st = s.stats || {};
  $("#perf-trades").textContent = st.trades ?? 0;
  $("#perf-wl").innerHTML = `<span class="pos">${st.wins ?? 0} kâr</span> / <span class="neg">${st.losses ?? 0} zarar</span>`;
  $("#perf-winrate").textContent = (st.win_rate ?? 0) + "%";
  $("#perf-avg").innerHTML = `<span class="${pctClass(st.avg_pnl ?? 0)}">${fmt(st.avg_pnl ?? 0)}</span>`;
  $("#perf-bestworst").innerHTML = `<span class="pos">${fmt(st.best ?? 0, 2)}</span> / <span class="neg">${fmt(st.worst ?? 0, 2)}</span>`;
  // Karar yorumu
  const verdict = $("#perf-verdict");
  if ((st.trades ?? 0) === 0) {
    verdict.style.display = "none";
  } else {
    verdict.style.display = "flex";
    const total = st.total_pnl ?? 0;
    if (total > 0) {
      verdict.className = "banner";
      verdict.style.cssText = "margin: var(--sp-4) 0 0; background: var(--ok-soft); border:1px solid rgba(52,211,153,.3); color:#6ee7b7; display:flex;";
      verdict.innerHTML = `✅ Bot şu ana kadar <b>+${fmt(total)} USDT kâr</b> etti (${st.trades} işlem, %${st.win_rate} başarı).`;
    } else if (total < 0) {
      verdict.className = "banner";
      verdict.style.cssText = "margin: var(--sp-4) 0 0; background: var(--err-soft); border:1px solid rgba(248,113,113,.3); color:#fca5a5; display:flex;";
      verdict.innerHTML = `⚠️ Bot şu ana kadar <b>${fmt(total)} USDT zararda</b> (${st.trades} işlem). Eşiği yükseltmeyi veya pariteyi değiştirmeyi düşünün.`;
    } else {
      verdict.style.display = "none";
    }
  }

  // Sides
  const coinSide = s.state.coin_side, moneySide = s.state.money_side;
  $("#side-coin-ex").textContent = coinSide || "—";
  $("#side-money-ex").textContent = moneySide || "—";
  const bal = s.engine?.balances || {};
  $("#side-coin-bal").innerHTML = renderBalances(bal[coinSide]);
  $("#side-money-bal").innerHTML = renderBalances(bal[moneySide]);

  // Health
  const tbody = $("#ex-health-tbody");
  const health = s.engine?.exchange_health || {};
  const names = Object.keys(health);
  if (!names.length) {
    tbody.innerHTML = `<tr><td colspan="5" class="empty">Henüz bağlantı kontrolü yapılmadı.</td></tr>`;
  } else {
    tbody.innerHTML = "";
    for (const name of names) {
      const h = health[name];
      const prices = s.engine?.last_prices?.[name] || {};
      const tr = document.createElement("tr");
      const pillCls = h.ok === true ? "ok" : (h.ok === false ? "err" : "off");
      const pillTxt = h.ok === true ? "OK" : (h.ok === false ? "HATA" : "Bilinmiyor");
      const tsTxt = h.ts ? new Date(h.ts * 1000).toLocaleTimeString() : "—";
      tr.innerHTML = `
        <td><b>${name}</b></td>
        <td><span class="pill ${pillCls}" style="padding:3px 9px;font-size:11px">${pillTxt}</span></td>
        <td class="mono">${prices.best_bid ? fmt(prices.best_bid, 8) : "—"}</td>
        <td class="mono">${prices.best_ask ? fmt(prices.best_ask, 8) : "—"}</td>
        <td class="dim">${tsTxt}</td>`;
      tbody.appendChild(tr);
    }
  }

  // Son trade'ler
  const tt = $("#recent-trades-tbody");
  const trades = s.recent_trades || [];
  if (!trades.length) {
    tt.innerHTML = `<tr><td colspan="5" class="empty"><div class="empty-icon">⌧</div>Henüz işlem yok.</td></tr>`;
  } else {
    tt.innerHTML = "";
    for (const r of trades) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="dim">${r.id}</td>
        <td class="mono dim">${shortTime(r.ts_utc)}</td>
        <td class="mono">${fmt(r.sell_value_usdt)} <span class="dim">@ ${r.coin_side}</span></td>
        <td class="mono">${fmt(r.buy_quote_usdt)} <span class="dim">@ ${r.money_side}</span></td>
        <td class="${pctClass(r.net_pnl_usdt)} mono">${fmt(r.net_pnl_usdt)}</td>`;
      tt.appendChild(tr);
    }
  }
}

function renderBalances(b) {
  if (!b) return '<span class="dim">—</span>';
  if (b._error) return `<span class="neg">Hata: ${escape(b._error)}</span>`;
  const parts = [];
  for (const [k, v] of Object.entries(b)) {
    if (parseFloat(v) > 0) parts.push(`<b>${escape(k)}</b> ${fmt(v, 6)}`);
  }
  return parts.length ? parts.join("<br>") : '<span class="dim">0</span>';
}
function shortTime(s) {
  if (!s) return "—";
  try { return new Date(s.endsWith("Z") ? s : s + "Z").toLocaleTimeString(); }
  catch { return s; }
}
function escape(s) {
  return String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

async function refreshSpreadChart() {
  if (currentView !== "dashboard") return;
  try {
    const d = await api("/api/spread-history");
    if (!d || !chartSpread) return;
    const labels = d.ts.map(s => shortTime(s));
    chartSpread.data.labels = labels;
    chartSpread.data.datasets[0].data = d.top;
    chartSpread.data.datasets[1].data = d.sim;
    chartSpread.update("none");
  } catch (_) {}
}
async function refreshPnlChart() {
  if (currentView !== "dashboard") return;
  try {
    const d = await api("/api/pnl-history");
    if (!d || !chartPnl) return;
    chartPnl.data.labels = d.ts.map(s => shortTime(s));
    chartPnl.data.datasets[0].data = d.cum_pnl;
    chartPnl.update("none");
  } catch (_) {}
}

// ---------- controls ----------
$("#btn-start").onclick = async () => {
  try { const r = await api("/api/start", { method: "POST" }); toast(r.ok ? "Bot başlatıldı" : "Hata", r.ok ? "ok" : "err"); }
  catch (e) { toast("Başlatma hatası: " + e.message, "err"); }
  refreshStatus();
};
$("#btn-stop").onclick = async () => {
  try { await api("/api/stop", { method: "POST" }); toast("Bot durduruldu", "ok"); }
  catch (e) { toast(e.message, "err"); }
  refreshStatus();
};
$("#btn-resume").onclick = async () => {
  try { const r = await api("/api/resume", { method: "POST" }); toast(r.ok ? "Devam ediyor" : r.error, r.ok ? "ok" : "err"); }
  catch (e) { toast(e.message, "err"); }
  refreshStatus();
};
$("#btn-reinit").onclick = async () => {
  try { await api("/api/reinitialize", { method: "POST" }); toast("Bakiyeler okundu, taraflar atandı", "ok"); }
  catch (e) { toast(e.message, "err"); }
  refreshStatus();
};
$("#btn-swap").onclick = async () => {
  if (!confirm("Coin ve Para taraflarını manuel değiştirmek istediğinizden emin misiniz? Bakiyeler buna uygun olmalı.")) return;
  try { await api("/api/swap-sides", { method: "POST" }); toast("Taraflar değiştirildi", "ok"); }
  catch (e) { toast(e.message, "err"); }
  refreshStatus();
};

// ---------- trades view ----------
let currentTrades = [];
async function loadTrades() {
  const limit = $("#trades-limit").value;
  const status = $("#trades-status").value;
  try {
    const r = await api(`/api/trades?limit=${limit}${status ? `&status=${status}` : ""}`);
    if (!r) return;
    currentTrades = r.trades || [];
    const tb = $("#trades-tbody");
    tb.innerHTML = "";
    if (!currentTrades.length) { $("#trades-empty").style.display = "block"; return; }
    $("#trades-empty").style.display = "none";
    for (const t of currentTrades) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="dim">${t.id}</td>
        <td class="mono dim">${t.ts_utc}</td>
        <td class="mono">${t.pair}</td>
        <td>${t.coin_side}</td>
        <td class="mono">${fmt(t.sell_amount, 6)}</td>
        <td class="mono">${fmt(t.sell_value_usdt)}</td>
        <td>${t.money_side}</td>
        <td class="mono">${fmt(t.buy_quote_usdt)}</td>
        <td class="mono">${fmt(t.buy_amount, 6)}</td>
        <td class="${pctClass(t.net_pnl_usdt)} mono">${fmt(t.net_pnl_usdt)}</td>
        <td class="mono">${fmt(t.spread_pct, 3)}</td>
        <td>${t.status}</td>
        <td><button class="btn ghost sm" data-trade="${t.id}">Detay</button></td>`;
      tb.appendChild(tr);
    }
    $$("#trades-tbody button[data-trade]").forEach(b =>
      b.onclick = () => showTradeDetail(parseInt(b.dataset.trade, 10))
    );
  } catch (e) { toast(e.message, "err"); }
}
$("#trades-refresh").onclick = loadTrades;
$("#trades-limit").onchange = loadTrades;
$("#trades-status").onchange = loadTrades;

function showTradeDetail(id) {
  const t = currentTrades.find(x => x.id === id);
  if (!t) return;
  const body = `<dl class="kv">
    ${Object.entries(t).map(([k, v]) => `<dt>${escape(k)}</dt><dd class="mono">${escape(v)}</dd>`).join("")}
  </dl>
  <h4 style="margin-top:14px; font-size:12px; color:var(--text-dim); text-transform:uppercase;">Raw JSON</h4>
  <pre>${escape(JSON.stringify(t, null, 2))}</pre>`;
  $("#trade-modal-body").innerHTML = body;
  $("#trade-modal").classList.add("open");
}
$("#trade-modal-close").onclick = () => $("#trade-modal").classList.remove("open");
$("#trade-modal").onclick = (e) => { if (e.target.id === "trade-modal") e.target.classList.remove("open"); };

// ---------- settings view ----------
$$("#settings-tabs button").forEach(b => b.onclick = () => {
  $$("#settings-tabs button").forEach(x => x.classList.toggle("active", x === b));
  $$(".settings-pane").forEach(p => p.style.display = (p.dataset.pane === b.dataset.tab) ? "block" : "none");
});

function fillSettings(cfg) {
  if (!cfg) return;
  // trading
  $("#s-pair").value = cfg.pair || "";
  $("#s-fixed_buy_usdt").value = cfg.trading?.fixed_buy_usdt ?? "";
  $("#s-min_spread_pct").value = cfg.trading?.min_spread_pct ?? "";
  $("#s-slippage_tolerance_pct").value = cfg.trading?.slippage_tolerance_pct ?? "";
  $("#s-tick_ms").value = cfg.trading?.tick_ms ?? "";
  $("#s-min_coin_amount").value = cfg.trading?.min_coin_amount ?? "";
  $("#s-paper_trading").checked = !!cfg.trading?.paper_trading;
  // risk
  $("#s-max_trades_per_day").value = cfg.risk?.max_trades_per_day ?? "";
  $("#s-consecutive_error_stop").value = cfg.risk?.consecutive_error_stop ?? "";
  $("#s-profit_target_usdt").value = cfg.risk?.profit_target_usdt ?? 0;
  $("#s-stop_loss_usdt").value = cfg.risk?.stop_loss_usdt ?? 0;
  // aktif risk profilini tespit et (degerler bir presete tam uyuyorsa isaretle)
  const presets = {
    safe:       { s: 1.0, sl: 0.15, b: 50 },
    balanced:   { s: 0.6, sl: 0.30, b: 100 },
    aggressive: { s: 0.3, sl: 0.60, b: 200 },
  };
  const cs = cfg.trading?.min_spread_pct, csl = cfg.trading?.slippage_tolerance_pct, cb = cfg.trading?.fixed_buy_usdt;
  $$("[data-preset]").forEach(x => {
    const p = presets[x.dataset.preset];
    x.classList.toggle("active", p && cs === p.s && csl === p.sl && cb === p.b);
  });
  // exchanges (api_key gösterilebilir/maskeli, secret yok)
  $("#s-whitebit-api_key").value = cfg.exchanges?.whitebit?.api_key || "";
  $("#s-whitebit-api_secret").value = "";
  $("#s-whitebit-taker_fee").value = cfg.exchanges?.whitebit?.taker_fee ?? "";
  $("#s-mexc-api_key").value = cfg.exchanges?.mexc?.api_key || "";
  $("#s-mexc-api_secret").value = "";
  $("#s-mexc-taker_fee").value = cfg.exchanges?.mexc?.taker_fee ?? "";
  // telegram
  $("#s-tg-enabled").checked = !!cfg.telegram?.enabled;
  $("#s-tg-bot_token").value = "";
  $("#s-tg-chat_id").value = cfg.telegram?.chat_id || "";
  // web
  $("#s-web-username").value = cfg.web?.username || "";
  $("#s-web-password").value = "";
}

async function saveSection(section) {
  let body = {};
  if (section === "trading") {
    body = {
      pair: $("#s-pair").value,
      trading: {
        fixed_buy_usdt: parseFloat($("#s-fixed_buy_usdt").value),
        min_spread_pct: parseFloat($("#s-min_spread_pct").value),
        slippage_tolerance_pct: parseFloat($("#s-slippage_tolerance_pct").value),
        tick_ms: parseInt($("#s-tick_ms").value, 10),
        min_coin_amount: parseFloat($("#s-min_coin_amount").value),
        paper_trading: $("#s-paper_trading").checked,
      },
    };
  } else if (section === "risk") {
    body = { risk: {
      max_trades_per_day: parseInt($("#s-max_trades_per_day").value, 10),
      consecutive_error_stop: parseInt($("#s-consecutive_error_stop").value, 10),
      profit_target_usdt: parseFloat($("#s-profit_target_usdt").value) || 0,
      stop_loss_usdt: parseFloat($("#s-stop_loss_usdt").value) || 0,
    } };
  } else if (section === "exchanges") {
    body = { exchanges: {
      whitebit: {
        api_key: $("#s-whitebit-api_key").value,
        api_secret: $("#s-whitebit-api_secret").value,
        taker_fee: parseFloat($("#s-whitebit-taker_fee").value),
      },
      mexc: {
        api_key: $("#s-mexc-api_key").value,
        api_secret: $("#s-mexc-api_secret").value,
        taker_fee: parseFloat($("#s-mexc-taker_fee").value),
      },
    } };
  } else if (section === "telegram") {
    body = { telegram: {
      enabled: $("#s-tg-enabled").checked,
      bot_token: $("#s-tg-bot_token").value,
      chat_id: $("#s-tg-chat_id").value,
    } };
  } else if (section === "web") {
    body = { web: {
      username: $("#s-web-username").value,
      password: $("#s-web-password").value,
    } };
  }
  try {
    const r = await api("/api/config", { method: "POST", body: JSON.stringify(body) });
    toast("Kaydedildi", "ok");
    // refresh
    refreshStatus();
  } catch (e) { toast("Kayıt hatası: " + e.message, "err"); }
}
$$("[data-save]").forEach(b => b.onclick = () => saveSection(b.dataset.save));

// risk profili butonlari
const presetNames = { safe: "Güvenli", balanced: "Dengeli", aggressive: "Agresif" };
$$("[data-preset]").forEach(b => b.onclick = async () => {
  const preset = b.dataset.preset;
  try {
    const r = await api("/api/risk-preset", { method: "POST", body: JSON.stringify({ preset }) });
    if (r.ok) {
      $$("[data-preset]").forEach(x => x.classList.toggle("active", x === b));
      // form alanlarini guncelle ki musteri yeni degerleri gorsun
      $("#s-min_spread_pct").value = r.applied.min_spread_pct;
      $("#s-slippage_tolerance_pct").value = r.applied.slippage_tolerance_pct;
      $("#s-fixed_buy_usdt").value = r.applied.fixed_buy_usdt;
      $("#s-max_trades_per_day").value = r.applied.max_trades_per_day;
      $("#preset-msg").innerHTML = `<span class="pos">✓ ${presetNames[preset]} profili uygulandı.</span> Değerleri aşağıdan ince ayar yapabilirsiniz.`;
      toast(presetNames[preset] + " risk profili uygulandı", "ok");
      refreshStatus();
    }
  } catch (e) {
    $("#preset-msg").innerHTML = `<span class="neg">Hata: ${escape(e.message)}</span>`;
  }
});

// Parite listesini yukle (iki borsada ortak)
$("#load-pairs")?.addEventListener("click", async (e) => {
  e.preventDefault();
  const cnt = $("#pairs-count");
  cnt.textContent = " yükleniyor…";
  try {
    const r = await api("/api/common-pairs");
    const dl = $("#pair-options");
    dl.innerHTML = (r.pairs || []).map(p => `<option value="${p}">`).join("");
    cnt.textContent = ` ✓ ${r.count} ortak parite yüklendi (yazınca öneri çıkar)`;
  } catch (e) {
    cnt.textContent = " ✗ yüklenemedi: " + e.message;
  }
});

// Otomatik baslatma toggle
$("#s-autostart")?.addEventListener("change", async (e) => {
  const msg = $("#autostart-msg");
  try {
    const r = await api("/api/autostart", { method: "POST", body: JSON.stringify({ enabled: e.target.checked }) });
    msg.innerHTML = r.enabled
      ? '<br><span class="pos">✓ Otomatik başlatma açık — Windows açılışında bot başlar.</span>'
      : '<br><span class="dim">Otomatik başlatma kapalı.</span>';
  } catch (err) {
    msg.innerHTML = '<br><span class="neg">✗ ' + escape(err.message) + "</span>";
    e.target.checked = !e.target.checked; // geri al
  }
});

async function loadAutostart() {
  try {
    const r = await api("/api/autostart");
    if (r && typeof r.enabled === "boolean") $("#s-autostart").checked = r.enabled;
  } catch (_) {}
}

// test buttons
$$("[data-test-ex]").forEach(b => b.onclick = async () => {
  const name = b.dataset.testEx;
  const msgEl = $(`#test-${name}-msg`);
  msgEl.textContent = "Test ediliyor…";
  msgEl.style.color = "var(--text-dim)";
  try {
    const r = await api(`/api/test/exchange/${name}`, { method: "POST" });
    msgEl.innerHTML = `<span class="pos">✓ OK</span> bid ${fmt(r.best_bid, 8)} / ask ${fmt(r.best_ask, 8)}`;
  } catch (e) {
    msgEl.innerHTML = `<span class="neg">✗ ${escape(e.message)}</span>`;
  }
});

$("#btn-test-telegram").onclick = async () => {
  const msgEl = $("#test-tg-msg");
  msgEl.textContent = "Gönderiliyor…";
  try {
    await api("/api/test/telegram", { method: "POST" });
    msgEl.innerHTML = `<span class="pos">✓ Gönderildi</span>`;
  } catch (e) {
    msgEl.innerHTML = `<span class="neg">✗ ${escape(e.message)}</span>`;
  }
};

// ---------- logs ----------
async function loadLogs() {
  if (currentView !== "logs") return;
  const n = $("#logs-n").value;
  const level = $("#logs-level").value;
  try {
    const r = await api(`/api/logs?n=${n}${level ? `&level=${level}` : ""}`);
    if (!r) return;
    const area = $("#log-area");
    const html = r.lines.map(ln => {
      let cls = "";
      if (/ERROR/.test(ln)) cls = "ln-error";
      else if (/WARNING|WARN/.test(ln)) cls = "ln-warn";
      else if (/INFO/.test(ln)) cls = "ln-info";
      return `<span class="${cls}">${escape(ln)}</span>`;
    }).join("\n");
    area.innerHTML = html || '<span class="dim">Log yok.</span>';
    if ($("#logs-autoscroll").checked) area.scrollTop = area.scrollHeight;
  } catch (e) { /* ignore */ }
}
$("#logs-level").onchange = loadLogs;
$("#logs-n").onchange = loadLogs;

// ---------- guncelleme ----------
async function checkUpdate() {
  try {
    const u = await api("/api/update/check");
    if (!u) return;
    if (u.local) $("#app-version").textContent = u.local;
    const banner = $("#update-banner");
    if (u.available) {
      $("#update-version").textContent = "v" + u.remote;
      $("#update-notes").textContent = u.notes ? "— " + u.notes : "";
      banner.style.display = "flex";
    } else {
      banner.style.display = "none";
    }
  } catch (_) {}
}
$("#btn-update")?.addEventListener("click", async () => {
  if (!confirm("Güncelleme indirilip kurulacak. Bot kısa süre (~15 sn) yeniden başlar. Devam edilsin mi?")) return;
  const btn = $("#btn-update");
  btn.disabled = true; btn.textContent = "Güncelleniyor…";
  try {
    const r = await api("/api/update/apply", { method: "POST" });
    toast(r.message || "Güncelleniyor…", "ok");
    // bot yeniden baslarken bekle, sonra sayfayi yenile
    setTimeout(() => {
      const wait = setInterval(async () => {
        try {
          const res = await fetch("/healthz");
          if (res.ok) { clearInterval(wait); location.reload(); }
        } catch (_) {}
      }, 2000);
    }, 4000);
  } catch (e) {
    toast("Güncelleme hatası: " + e.message, "err");
    btn.disabled = false; btn.textContent = "Güncelle";
  }
});

// ---------- boot ----------
window.addEventListener("DOMContentLoaded", () => {
  initCharts();
  refreshStatus();
  refreshSpreadChart();
  refreshPnlChart();
  checkUpdate();

  setInterval(refreshStatus, 2000);
  setInterval(refreshSpreadChart, 3000);
  setInterval(refreshPnlChart, 10000);
  setInterval(() => { if (currentView === "logs") loadLogs(); }, 3000);
  setInterval(checkUpdate, 3600000); // saatte bir guncelleme kontrolu
});
