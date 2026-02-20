let strategyAvailableCount = null;
/** Lookback windows used for auto-compare (frequency vs omission). */
const STRATEGY_LOOKBACKS = [5, 10, 20];
const strategyAiState = {
  backtest: null,
  compare: null,
};

function invalidateStrategyAiState(messageKey = "strategy_ai_need_both") {
  strategyAiState.backtest = null;
  strategyAiState.compare = null;
  const statusEl = document.getElementById("strategyAiStatus");
  const bulletsEl = document.getElementById("strategyAiBullets");
  const runAiBtn = document.getElementById("runStrategyAiBtn");
  if (runAiBtn) runAiBtn.disabled = true;
  if (statusEl) statusEl.textContent = t(messageKey, "Please run backtest and auto compare first.");
  if (bulletsEl) bulletsEl.innerHTML = "";
}

function markBacktestReady(data) {
  strategyAiState.backtest = data;
  strategyAiState.compare = null;
  const statusEl = document.getElementById("strategyAiStatus");
  const runAiBtn = document.getElementById("runStrategyAiBtn");
  if (runAiBtn) runAiBtn.disabled = true;
  if (statusEl) {
    statusEl.textContent = t(
      "strategy_ai_need_compare",
      "Run auto compare after backtest, then AI analysis will unlock.",
    );
  }
}

function markCompareReady(data) {
  strategyAiState.compare = data;
  const ready = Boolean(strategyAiState.backtest && strategyAiState.compare);
  const runAiBtn = document.getElementById("runStrategyAiBtn");
  const statusEl = document.getElementById("strategyAiStatus");
  if (runAiBtn) runAiBtn.disabled = !ready;
  if (statusEl && ready) statusEl.textContent = t("strategy_ai_run", "Run AI Analysis");
}

function syncStrategyLimitControls(source) {
  const rangeEl = document.getElementById("drawLimitRange");
  const inputEl = document.getElementById("drawLimitInput");
  const useAllEl = document.getElementById("useAllDraws");
  const hintEl = document.getElementById("drawLimitHint");

  let value = source === "range" ? Number(rangeEl.value) : Number(inputEl.value || rangeEl.value);
  if (!Number.isFinite(value) || value < 1) value = 1;
  const maxAllowed = Number(rangeEl.max || 1);
  if (value > maxAllowed) value = maxAllowed;

  rangeEl.value = String(value);
  inputEl.value = String(value);
  rangeEl.disabled = useAllEl.checked;
  inputEl.disabled = useAllEl.checked;

  const maxText = strategyAvailableCount ? ` / ${t("history_window_max", "max")} ${strategyAvailableCount}` : "";
  const modeText = useAllEl.checked
    ? t("history_window_all", "all collected draws selected")
    : `${t("history_window_current", "current limit:")} ${value}${maxText}`;
  hintEl.textContent = `${t("insights_hint", "History window:")} ${modeText}`;
}

async function refreshHistoryData(showStatus = true) {
  const statusEl = document.getElementById("historyStatus");
  try {
    const data = await apiPost("/api/v1/history/lottolyzer/auto-update?pages=3", {});
    if (showStatus) {
      statusEl.textContent =
        data.updated_from_remote === false
          ? t("strategy_using_local", "Using local data.")
          : t("strategy_update_ok", "Latest draw data updated.");
    }
  } catch {
    if (showStatus) statusEl.textContent = t("strategy_update_fail", "Auto update failed, using local data.");
  }
}

async function loadStrategyContext() {
  const useAll = document.getElementById("useAllDraws").checked;
  const drawLimit = Number(document.getElementById("drawLimitInput").value || "30");
  const query = useAll ? "" : `?draw_limit=${drawLimit}`;
  const ctx = await apiGet(`/api/v1/history/lottolyzer/context${query}`);

  strategyAvailableCount = ctx.available_record_count || ctx.record_count || null;
  const rangeEl = document.getElementById("drawLimitRange");
  const inputEl = document.getElementById("drawLimitInput");
  if (strategyAvailableCount) {
    rangeEl.max = String(strategyAvailableCount);
    inputEl.max = String(strategyAvailableCount);
  }
  syncStrategyLimitControls("input");
  renderHistoryPreview(ctx.recent_records || []);
  return ctx;
}

function renderStrategyVisual(result, records = []) {
  const visual = document.getElementById("strategyVisual");
  visual.innerHTML = "";
  const points = Array.isArray(result.points) ? result.points : [];
  if (points.length === 0) {
    const msg = document.createElement("p");
    msg.className = "muted";
    msg.textContent = t("strategy_visual_empty", "No rounds to display (increase history or reduce lookback).");
    visual.appendChild(msg);
    return;
  }
  // Points are newest-first (index 0 = most recent). Show the 5 most recent rounds in that order.
  points.slice(0, 5).forEach((p) => {
    const block = document.createElement("div");
    block.className = "number-panel";

    const meta = document.createElement("div");
    meta.className = "muted";
    const rec = Array.isArray(records) ? records[p.index] : null;
    const drawLabel = rec?.draw ? `${rec.draw}` : `#${p.index + 1}`;
    const dateLabel = rec?.date ? ` (${rec.date})` : "";
    meta.textContent = `${drawLabel}${dateLabel}`;
    block.appendChild(meta);

    const predicted = Array.isArray(p.predicted) ? p.predicted : [];
    const actual = Array.isArray(p.actual) ? p.actual : [];
    const hitNumbers = predicted.filter((n) => actual.includes(n));
    renderMarkSixRow(block, t("strategy_visual_predicted", "Predicted"), predicted);
    renderMarkSixRow(block, t("strategy_visual_actual", "Actual"), actual);
    renderMarkSixRow(block, t("strategy_visual_hits", "Hits"), hitNumbers);

    visual.appendChild(block);
  });
}

async function runBacktest() {
  const btn = document.getElementById("runBtn");
  const output = document.getElementById("output");
  output.textContent = t("loading", "Loading...");
  btn.disabled = true;
  const originalLabel = btn.textContent;
  btn.textContent = t("loading", "Loading...");

  try {
    const ctx = await loadStrategyContext();
    const draws = ctx.recent_draws || [];
    if (draws.length < 6) {
      const visual = document.getElementById("strategyVisual");
      if (visual) visual.innerHTML = "";
      output.textContent = t("strategy_need_data", "Need at least 6 draws for meaningful backtest.");
      return;
    }

    const payload = {
      strategy: document.getElementById("strategy").value,
      lookback_window: Number(document.getElementById("lookback").value),
      draws,
    };

    output.textContent = t("strategy_running", "Running backtest...");
    const result = await apiPost("/api/v1/strategy/backtest", payload);
    const records = ctx.recent_records || [];
    renderStrategyVisual(result, records);
    // Recent 5 rounds = first 5 points (newest-first)
    const best = (result.points || []).slice(0, 5).map((p) => p.red_hits);
    const strategyLabel =
      payload.strategy === "frequency"
        ? t("strategy_frequency", "frequency")
        : t("strategy_omission", "omission");
    const recentDetailLines = (result.points || [])
      .slice(0, 5)
      .map((p) => {
        const rec = Array.isArray(records) ? records[p.index] : null;
        const drawLabel = rec?.draw ? `${rec.draw}` : `#${p.index + 1}`;
        const predicted = Array.isArray(p.predicted) ? p.predicted : [];
        const actual = Array.isArray(p.actual) ? p.actual : [];
        const hitNumbers = predicted.filter((n) => actual.includes(n));
        return `${drawLabel} | ${t("strategy_visual_predicted", "Predicted")}: ${predicted.join(",")} | ${t(
          "strategy_visual_actual",
          "Actual",
        )}: ${actual.join(",")} | ${t("strategy_visual_hits", "Hits")}: ${
          hitNumbers.length ? hitNumbers.join(",") : "-"
        } (${p.red_hits})`;
      });
    const sep = t("strategy_output_sep", ": ");
    const overviewLine = t("strategy_output_analyzed_periods", "Analyzed %s draws").replace("%s", draws.length);
    output.textContent = [
      `${t("strategy_output_overview_prefix", "Overview")}${sep}${overviewLine}`,
      `${t("strategy_output_window_prefix", "History window")}${sep}${draws.length}；${t("strategy_output_strategy_prefix", "Strategy")}${sep}${strategyLabel}`,
      `${t("strategy_output_rounds_prefix", "Backtest rounds")}${sep}${result.rounds}`,
      `${t("strategy_output_avg_prefix", "Average hits")}${sep}${result.avg_red_hits}${t("strategy_output_balls", " hits")}`,
      `${t("strategy_output_recent_prefix", "Recent 5 rounds hits")}${sep}${best.join("、")}`,
      `${t("strategy_output_hit_detail_title", "Recent 5 rounds detail (predicted / actual / hits)")}${sep}`,
      ...recentDetailLines,
      `${t("strategy_output_tip_prefix", "Interpretation tip")}${sep}${t("strategy_output_tip", "Use this as a comparison tool, not a guarantee.")}`,
    ].join("\n");

    markBacktestReady({
      strategy: payload.strategy,
      lookbackWindow: payload.lookback_window,
      drawCount: draws.length,
      rounds: result.rounds,
      avgHits: Number(result.avg_red_hits || 0),
      recentHits: best,
      result,
    });

    localStorage.setItem("lastBacktest", JSON.stringify(result));
    localStorage.setItem("strategyDrawLimit", String(document.getElementById("drawLimitInput").value));
    localStorage.setItem("strategyUseAllDraws", document.getElementById("useAllDraws").checked ? "1" : "0");
  } catch (error) {
    const visual = document.getElementById("strategyVisual");
    if (visual) visual.innerHTML = "";
    output.textContent = `${t("error_prefix", "Error:")} ${error.message}`;
  } finally {
    btn.disabled = false;
    btn.textContent = originalLabel;
  }
}

function summarizeBacktestResult(result) {
  const hits = (result.points || []).map((p) => Number(p.red_hits || 0));
  const rounds = hits.length;
  if (!rounds) return { avg: 0, sd: 0, last5Avg: 0, rounds: 0 };
  const avg = hits.reduce((a, b) => a + b, 0) / rounds;
  const variance = hits.reduce((acc, v) => acc + (v - avg) ** 2, 0) / rounds;
  const sd = Math.sqrt(variance);
  const tail = hits.slice(-5);
  const last5Avg = tail.length ? tail.reduce((a, b) => a + b, 0) / tail.length : 0;
  return { avg, sd, last5Avg, rounds };
}

function formatStatsLine(label, stats) {
  return `${label} | ${t("strategy_compare_metric_avg", "avg hits")}: ${stats.avg.toFixed(3)} | ${t(
    "strategy_compare_metric_sd",
    "std dev",
  )}: ${stats.sd.toFixed(3)} | ${t("strategy_compare_metric_last5", "last5 avg")}: ${stats.last5Avg.toFixed(
    3,
  )} | ${t("strategy_compare_metric_rounds", "rounds")}: ${stats.rounds}`;
}

function normalizeStrategyAiBullets(aiBullets, fallbackBullets) {
  const cleaned = (Array.isArray(aiBullets) ? aiBullets : [])
    .map((x) => (typeof x === "string" ? x.trim() : ""))
    .filter(Boolean);
  const merged = [...cleaned, ...fallbackBullets.filter(Boolean)];
  const unique = [];
  merged.forEach((line) => {
    if (!unique.includes(line)) unique.push(line);
  });
  return unique.slice(0, 6);
}

async function renderStrategyAiAnalysis({
  aiModel,
  strategy,
  lookbackWindow,
  drawCount,
  rounds,
  avgHits,
  recentHits,
  compareRows = [],
  compareSummary = [],
}) {
  const statusEl = document.getElementById("strategyAiStatus");
  const bulletsEl = document.getElementById("strategyAiBullets");
  statusEl.textContent = t("strategy_ai_loading", "Generating AI analysis...");
  bulletsEl.innerHTML = "";

  const strategyLabel = strategy === "frequency" ? t("strategy_frequency", "frequency") : t("strategy_omission", "omission");
  const fallbackBullets = [
    t(
      "strategy_ai_fallback_1",
      "This run is based on a deterministic backtest, so identical settings produce identical results.",
    ),
    `${t(
      "strategy_ai_fallback_2",
      "Average hits should be interpreted together with volatility and not as a guarantee.",
    )} (${avgHits.toFixed(3)})`,
    `${t("strategy_ai_fallback_3", "Use the last 5 rounds to check short-term stability.")} (${
      recentHits.join("、") || "-"
    })`,
    t(
      "strategy_ai_fallback_4",
      "Compare multiple lookback windows before deciding which strategy is more stable.",
    ),
  ];

  try {
    const ai = await apiPost("/api/v1/ai/explain", {
      model: aiModel,
      lang: currentLang(),
      task: "strategy_backtest_analysis",
      summary: {
        strategy,
        strategy_label: strategyLabel,
        lookback_window: lookbackWindow,
        draw_count: drawCount,
        rounds,
        avg_red_hits: avgHits,
        recent_5_hits: recentHits,
        auto_compare_rows: compareRows,
        auto_compare_text: compareSummary,
      },
    });

    const bullets = normalizeStrategyAiBullets(ai.bulletpoints, fallbackBullets);
    const finalBullets = bullets.length >= 4 ? bullets : [...bullets, ...fallbackBullets].slice(0, 4);
    bulletsEl.innerHTML = `<ul>${finalBullets.map((b) => `<li>${b}</li>`).join("")}</ul>`;
    statusEl.textContent = ai.status === "ok" ? t("strategy_ai_ready", "AI analysis ready.") : t("strategy_ai_fail", "AI analysis unavailable. Showing fallback notes.");
  } catch {
    bulletsEl.innerHTML = `<ul>${fallbackBullets.map((b) => `<li>${b}</li>`).join("")}</ul>`;
    statusEl.textContent = t("strategy_ai_fail", "AI analysis unavailable. Showing fallback notes.");
  }
}

async function runAutoCompare() {
  const compareOutput = document.getElementById("compareOutput");
  const btn = document.getElementById("autoCompareBtn");
  const originalLabel = btn.textContent;
  compareOutput.textContent = t("strategy_compare_loading", "Running auto compare...");
  btn.disabled = true;
  btn.textContent = t("strategy_compare_loading", "Running auto compare...");

  try {
    const ctx = await loadStrategyContext();
    const draws = ctx.recent_draws || [];
    const lookbacks = STRATEGY_LOOKBACKS;
    if (draws.length <= Math.max(...lookbacks)) {
      compareOutput.textContent = t("strategy_compare_insufficient", "Not enough draws to compare selected lookback windows.");
      btn.disabled = false;
      btn.textContent = originalLabel;
      return;
    }

    const jobs = [];
    const labels = [];
    for (const strategy of ["frequency", "omission"]) {
      for (const lookback of lookbacks) {
        jobs.push(apiPost("/api/v1/strategy/backtest", { strategy, lookback_window: lookback, draws }));
        labels.push({ strategy, lookback });
      }
    }

    const responses = await Promise.all(jobs);
    const rows = labels.map((meta, i) => {
      const stats = summarizeBacktestResult(responses[i]);
      return { ...meta, stats };
    });

    const byLookback = {};
    for (const lb of lookbacks) {
      byLookback[lb] = {
        frequency: rows.find((r) => r.strategy === "frequency" && r.lookback === lb)?.stats,
        omission: rows.find((r) => r.strategy === "omission" && r.lookback === lb)?.stats,
      };
    }

    const sep = t("strategy_output_sep", ": ");
    const lines = [];
    lines.push(`${t("strategy_compare_part_all", "All-round average hits")}${sep}`);
    rows.forEach((r) => {
      const strategyLabel = r.strategy === "frequency" ? t("strategy_frequency", "frequency") : t("strategy_omission", "omission");
      lines.push(formatStatsLine(`${strategyLabel} | lookback ${r.lookback}`, r.stats));
    });

    lines.push("");
    lines.push(`${t("strategy_compare_part_stability", "Same lookback stability: frequency vs omission")}${sep}`);
    lookbacks.forEach((lb) => {
      const pair = byLookback[lb];
      if (!pair.frequency || !pair.omission) return;
      const better = pair.frequency.sd <= pair.omission.sd ? t("strategy_frequency", "frequency") : t("strategy_omission", "omission");
      lines.push(
        `lookback ${lb} -> ${t("strategy_frequency", "frequency")} SD ${pair.frequency.sd.toFixed(
          3,
        )} vs ${t("strategy_omission", "omission")} SD ${pair.omission.sd.toFixed(3)}; ${better} ${t(
          "strategy_output_tip_prefix",
          "Interpretation tip",
        )}`,
      );
    });

    lines.push("");
    lines.push(`${t("strategy_compare_part_sensitivity", "Lookback sensitivity (5/10/20)")}${sep}`);
    for (const strategy of ["frequency", "omission"]) {
      const sRows = rows.filter((r) => r.strategy === strategy);
      const avgs = sRows.map((r) => r.stats.avg);
      const spread = Math.max(...avgs) - Math.min(...avgs);
      const strategyLabel = strategy === "frequency" ? t("strategy_frequency", "frequency") : t("strategy_omission", "omission");
      lines.push(`${strategyLabel} avg spread (max-min): ${spread.toFixed(3)}`);
    }

    lines.push("");
    lines.push(`${t("strategy_compare_tip", "Tip: prefer higher average hits and lower std dev at the same time.")}`);
    compareOutput.textContent = lines.join("\n");
    markCompareReady({
      drawCount: draws.length,
      rows,
      byLookback,
      textSummary: lines,
    });
  } catch (error) {
    compareOutput.textContent = `${t("error_prefix", "Error:")} ${error.message}`;
    strategyAiState.compare = null;
    const runAiBtn = document.getElementById("runStrategyAiBtn");
    if (runAiBtn) runAiBtn.disabled = true;
  } finally {
    btn.disabled = false;
    btn.textContent = originalLabel;
  }
}

async function runStrategyAiManual() {
  if (!strategyAiState.backtest || !strategyAiState.compare) {
    invalidateStrategyAiState("strategy_ai_need_both");
    return;
  }

  await renderStrategyAiAnalysis({
    aiModel: document.getElementById("strategyAiModel").value,
    strategy: strategyAiState.backtest.strategy,
    lookbackWindow: strategyAiState.backtest.lookbackWindow,
    drawCount: strategyAiState.backtest.drawCount,
    rounds: strategyAiState.backtest.rounds,
    avgHits: strategyAiState.backtest.avgHits,
    recentHits: strategyAiState.backtest.recentHits,
    compareRows: strategyAiState.compare.rows,
    compareSummary: strategyAiState.compare.textSummary,
  });
}

async function initializeStrategyPage() {
  const savedLimit = Number(localStorage.getItem("strategyDrawLimit") || "30");
  if (savedLimit > 0) {
    document.getElementById("drawLimitRange").value = String(savedLimit);
    document.getElementById("drawLimitInput").value = String(savedLimit);
  }
  document.getElementById("useAllDraws").checked = localStorage.getItem("strategyUseAllDraws") === "1";

  await refreshHistoryData(false);
  await loadStrategyContext();
  invalidateStrategyAiState("strategy_ai_need_backtest");
}

document.getElementById("drawLimitRange").addEventListener("input", async () => {
  syncStrategyLimitControls("range");
  invalidateStrategyAiState("strategy_ai_need_backtest");
  await loadStrategyContext();
});
document.getElementById("drawLimitInput").addEventListener("input", async () => {
  syncStrategyLimitControls("input");
  invalidateStrategyAiState("strategy_ai_need_backtest");
  await loadStrategyContext();
});
document.getElementById("useAllDraws").addEventListener("change", async () => {
  syncStrategyLimitControls("input");
  invalidateStrategyAiState("strategy_ai_need_backtest");
  await loadStrategyContext();
});
document.getElementById("refreshHistoryBtn").addEventListener("click", async () => {
  await refreshHistoryData(true);
  invalidateStrategyAiState("strategy_ai_need_backtest");
  await loadStrategyContext();
});
document.getElementById("strategy").addEventListener("change", () => {
  invalidateStrategyAiState("strategy_ai_need_backtest");
});
document.getElementById("lookback").addEventListener("input", () => {
  invalidateStrategyAiState("strategy_ai_need_backtest");
});
document.getElementById("runBtn").addEventListener("click", runBacktest);
document.getElementById("autoCompareBtn").addEventListener("click", runAutoCompare);
document.getElementById("runStrategyAiBtn").addEventListener("click", runStrategyAiManual);
document.addEventListener("languageChanged", () => {
  syncStrategyLimitControls("input");
  const statusEl = document.getElementById("strategyAiStatus");
  if (statusEl && !strategyAiState.backtest) {
    statusEl.textContent = t("strategy_ai_need_backtest", "Run backtest first.");
  } else if (statusEl && strategyAiState.backtest && !strategyAiState.compare) {
    statusEl.textContent = t(
      "strategy_ai_need_compare",
      "Run auto compare after backtest, then AI analysis will unlock.",
    );
  } else if (statusEl && strategyAiState.backtest && strategyAiState.compare) {
    statusEl.textContent = t("strategy_ai_run", "Run AI Analysis");
  }
});

initializeStrategyPage();
