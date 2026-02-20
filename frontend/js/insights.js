let availableRecordCount = null;
/** Set after a successful analyze(); used by mystic recommendation. */
let lastInsightsContext = null;

function syncDrawLimitControls(source) {
  const rangeEl = document.getElementById("drawLimitRange");
  const inputEl = document.getElementById("drawLimitInput");
  const useAllEl = document.getElementById("useAllDraws");
  const hintEl = document.getElementById("drawLimitHint");

  let value =
    source === "range" ? Number(rangeEl.value) : Number(inputEl.value || rangeEl.value);
  if (!Number.isFinite(value) || value < 1) value = 1;

  const maxAllowed = Number(rangeEl.max || 1);
  if (value > maxAllowed) value = maxAllowed;

  rangeEl.value = String(value);
  inputEl.value = String(value);

  const disabled = useAllEl.checked;
  rangeEl.disabled = disabled;
  inputEl.disabled = disabled;

  const maxText = availableRecordCount ? ` / ${t("history_window_max", "max")} ${availableRecordCount}` : "";
  const modeText = disabled
    ? t("history_window_all", "all collected draws selected")
    : `${t("history_window_current", "current limit:")} ${value}${maxText}`;
  hintEl.textContent = `${t("insights_hint", "History window:")} ${modeText}`;
}

async function initializeDrawLimit() {
  const rangeEl = document.getElementById("drawLimitRange");
  const inputEl = document.getElementById("drawLimitInput");
  const useAllEl = document.getElementById("useAllDraws");
  const statusEl = document.getElementById("historyStatus");

  try {
    const ctx = await apiGet("/api/v1/history/lottolyzer/context");
    availableRecordCount = ctx.available_record_count || ctx.record_count || null;
    if (availableRecordCount) {
      rangeEl.max = String(availableRecordCount);
      inputEl.max = String(availableRecordCount);
    }
  } catch {
    // Keep defaults if history context is temporarily unavailable.
  }

  const savedLimit = Number(localStorage.getItem("drawLimitValue") || "30");
  if (savedLimit > 0) {
    rangeEl.value = String(savedLimit);
    inputEl.value = String(savedLimit);
  }
  useAllEl.checked = localStorage.getItem("useAllDraws") === "1";

  // Do not auto-update on load; only when user clicks "更新最新攪珠資料"
  if (statusEl) {
    statusEl.textContent = t("insights_history_ready", "Using local data. Click \"Refresh\" to fetch latest.");
  }

  syncDrawLimitControls("input");
}

async function loadInsightsContext() {
  const drawLimit = Number(document.getElementById("drawLimitInput").value || "30");
  const useAllDraws = document.getElementById("useAllDraws").checked;
  const query = useAllDraws ? "" : `?draw_limit=${drawLimit}`;
  const ctx = await apiGet(`/api/v1/history/lottolyzer/context${query}`);
  renderHistoryPreview(ctx.recent_records || []);
  return ctx;
}

async function analyze() {
  const btn = document.getElementById("analyzeBtn");
  const drawLimit = Number(document.getElementById("drawLimitInput").value || "30");
  const useAllDraws = document.getElementById("useAllDraws").checked;
  const freqOutput = document.getElementById("freqOutput");
  const oddEvenOutput = document.getElementById("oddEvenOutput");
  const historyContextOutput = document.getElementById("historyContextOutput");
  const aiRecommendVisual = document.getElementById("aiRecommendVisual");
  const aiBullets = document.getElementById("aiBullets");
  const aiRiskNotes = document.getElementById("aiRiskNotes");
  const freqVisual = document.getElementById("freqVisual");
  const omissionVisual = document.getElementById("omissionVisual");
  const algoRecommendations = document.getElementById("algoRecommendations");
  const algoConsensusNote = document.getElementById("algoConsensusNote");
  const hotColdPanel = document.getElementById("hotColdPanel");
  const hotColdOutput = document.getElementById("hotColdOutput");
  const pairAffinityOutput = document.getElementById("pairAffinityOutput");
  const freqChart = document.getElementById("freqChart");
  const oddEvenChart = document.getElementById("oddEvenChart");
  const aiModel = document.getElementById("aiModel").value;

  const loadingText = t("loading", "Loading...");
  freqOutput.textContent = loadingText;
  oddEvenOutput.textContent = loadingText;
  historyContextOutput.textContent = loadingText;
  aiRecommendVisual.innerHTML = "";
  aiBullets.innerHTML = "";
  aiRiskNotes.textContent = "";
  algoRecommendations.innerHTML = "";
  if (algoConsensusNote) algoConsensusNote.textContent = "";
  if (hotColdPanel) hotColdPanel.innerHTML = "";
  if (hotColdOutput) hotColdOutput.textContent = "";
  if (pairAffinityOutput) pairAffinityOutput.textContent = "";
  if (freqVisual) freqVisual.innerHTML = "";
  if (omissionVisual) omissionVisual.innerHTML = "";
  if (freqChart) freqChart.innerHTML = "";
  if (oddEvenChart) oddEvenChart.innerHTML = "";
  const mysticSetsEl = document.getElementById("mysticSets");
  const mysticStatusEl = document.getElementById("mysticStatus");
  if (mysticSetsEl) mysticSetsEl.innerHTML = "";
  if (mysticStatusEl) mysticStatusEl.textContent = "";
  btn.disabled = true;
  const originalLabel = btn.textContent;
  btn.textContent = loadingText;

  try {
    let parsed = { parsed_count: 0, draws: [] };
    let fullHistoryContext = null;
    let draws = [];
    const selectedWindow = useAllDraws ? "all" : String(drawLimit);
    const query = useAllDraws ? "" : `?draw_limit=${drawLimit}`;
    fullHistoryContext = await apiGet(`/api/v1/history/lottolyzer/context${query}`);
    draws = fullHistoryContext?.recent_draws || [];
    parsed = { parsed_count: draws.length, draws };
    renderHistoryPreview(fullHistoryContext?.recent_records || []);

    const extraFreq = fullHistoryContext?.record_level_summary?.extra_frequency || null;
    const recoPayload = draws.length ? { draws, ...(extraFreq && Object.keys(extraFreq).length ? { extra_frequency: extraFreq } : {}) } : { draws: [] };

    const [freq, oddEven, omission, sumDist, baseline, reco, streaks, pairMatrix] = await Promise.all([
      apiPost("/api/v1/analytics/frequency", { draws }),
      apiPost("/api/v1/analytics/odd-even", { draws }),
      apiPost("/api/v1/analytics/omission", { draws, top_n: 6 }),
      apiPost("/api/v1/analytics/sum-distribution", { draws, bin_size: 20 }),
      apiPost("/api/v1/analytics/hit-baseline", { pick_size: 6 }),
      apiPost("/api/v1/recommendations", recoPayload),
      draws.length ? apiPost("/api/v1/analytics/streaks", { draws }) : Promise.resolve({ hot: [], cold: [], hot_streaks: {}, cold_streaks: {} }),
      draws.length ? apiPost("/api/v1/analytics/pair-matrix", { draws }) : Promise.resolve({ matrix: {} }),
    ]);

    const topFrequency = Object.entries(freq.frequencies)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10);
    const topFrequencyNumbers = topFrequency.map(([n]) => Number(n));
    const omissionTop = Array.isArray(omission.recommended) ? omission.recommended : [];

    const topFreqStr = topFrequency
      .slice(0, 5)
      .map(([n, c]) => `${String(n).padStart(2, "0")}(${c})`)
      .join("、");
    freqOutput.textContent = t("insights_freq_output", "Analyzed %1 draws; top frequency: %2")
      .replace("%1", parsed.parsed_count)
      .replace("%2", topFreqStr);
    oddEvenOutput.textContent = t("insights_odd_even_output", "Odd/even mainly 3:3, 2:4, 4:2. Sum mean ~%1, baseline expected hits %2.")
      .replace("%1", sumDist.mean)
      .replace("%2", baseline.expected_hits.toFixed(3));

    if (freqVisual) {
      renderMarkSixRow(freqVisual, "Top 10", topFrequencyNumbers);
    }
    if (omissionVisual) {
      renderMarkSixRow(omissionVisual, "Top 6", omissionTop);
    }

    if (freqChart && freq.frequencies) {
      renderFreqChart(freqChart, freq.frequencies);
    }
    if (oddEvenChart && oddEven.distribution && oddEven.distribution.length) {
      renderOddEvenChart(oddEvenChart, oddEven.distribution);
    }

    historyContextOutput.textContent = t("insights_context_output", "Source: %1; collected %2 draws; analysis window %3 (%4).")
      .replace("%1", fullHistoryContext?.source || "-")
      .replace("%2", fullHistoryContext?.available_record_count ?? 0)
      .replace("%3", parsed.parsed_count)
      .replace("%4", selectedWindow);

    renderAlgorithmRecommendations(algoRecommendations, reco);

    if (algoConsensusNote) {
      let note = t("insights_consensus_note", "Final consensus uses recency weighting, sum-range & zone balance.");
      if (extraFreq && Object.keys(extraFreq).length) {
        note += " " + t("insights_extra_frequency_note", "Extra-number signal included in recommendations.");
      }
      algoConsensusNote.textContent = note;
    }

    if (hotColdPanel && streaks) {
      const hot = Array.isArray(streaks.hot) ? streaks.hot : [];
      const cold = Array.isArray(streaks.cold) ? streaks.cold : [];
      if (hot.length || cold.length) {
        if (hot.length) {
          renderMarkSixRow(hotColdPanel, t("insights_hot_label", "Hot (3+ consecutive)"), hot);
        }
        if (cold.length) {
          renderMarkSixRow(hotColdPanel, t("insights_cold_label", "Cold (20+ absent)"), cold);
        }
      }
      if (hotColdOutput) {
        hotColdOutput.textContent = hot.length || cold.length
          ? `${hot.length} hot, ${cold.length} cold (from last ${draws.length} draws)`
          : t("strategy_preview_empty", "No hot/cold streaks in this window.");
      }
    }

    if (pairAffinityOutput && pairMatrix && pairMatrix.matrix) {
      const entries = Object.entries(pairMatrix.matrix)
        .map(([key, count]) => ({ key, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 12);
      if (entries.length) {
        const fmt = (k) => k.replace(/^\((\d+),(\d+)\)$/, (_, a, b) => `${String(a).padStart(2, "0")}–${String(b).padStart(2, "0")}`);
        pairAffinityOutput.textContent = entries
          .map((e) => `${fmt(e.key)}: ${e.count}`)
          .join(" · ");
      } else {
        pairAffinityOutput.textContent = t("strategy_preview_empty", "No pair data in this window.");
      }
    }

    const ai = await apiPost("/api/v1/ai/explain", {
      model: aiModel,
      lang: currentLang(),
      task: "number_recommendation",
      summary: {
        local_draws_summary: {
          parsed_count: parsed.parsed_count,
          top_frequency: topFrequency,
          omission_top6: omissionTop,
          odd_even: oddEven.distribution,
          sum_distribution: sumDist.distribution,
          hit_baseline: baseline,
        },
        full_history_context: fullHistoryContext,
        algorithm_recommendations: reco,
        hot_cold_streaks: streaks
          ? { hot: streaks.hot || [], cold: streaks.cold || [] }
          : { hot: [], cold: [] },
        pair_affinity: pairMatrix?.matrix
          ? { top_pairs: Object.entries(pairMatrix.matrix)
              .map(([key, count]) => ({ pair: key, count }))
              .sort((a, b) => b.count - a.count)
              .slice(0, 20) }
          : { top_pairs: [] },
        request_time_iso: new Date().toISOString(),
        run_id: Date.now(),
      },
    });

    const recommendation = ai.recommendation;
    const aiNumbers =
      recommendation && Array.isArray(recommendation.recommended_numbers)
        ? recommendation.recommended_numbers
        : recommendation && Array.isArray(recommendation.numbers)
          ? recommendation.numbers
          : null;
    const hasAiBullets =
      (Array.isArray(ai.bulletpoints) && ai.bulletpoints.length >= 4) ||
      (recommendation && Array.isArray(recommendation.analysis_bullets) && recommendation.analysis_bullets.length >= 4);

    if (aiNumbers && aiNumbers.length === 6) {
      renderMarkSixRow(aiRecommendVisual, "AI", aiNumbers);
      let bullets = buildNaturalBullets(recommendation, ai.bulletpoints);
      if (bullets.length < 4) {
        bullets = [...bullets, ...buildConsensusFallbackBullets(reco)].slice(0, 6);
      }
      aiBullets.innerHTML = `<ul>${bullets.map((b) => `<li>${b}</li>`).join("")}</ul>`;
      if (Array.isArray(recommendation.risk_notes)) {
        aiRiskNotes.innerHTML = recommendation.risk_notes.map((x) => `• ${x}`).join("<br>");
      } else {
        aiRiskNotes.textContent = "";
      }
    } else {
      renderMarkSixRow(aiRecommendVisual, "Consensus", reco.final_consensus?.numbers || []);
      let bullets;
      if (hasAiBullets) {
        const raw =
          Array.isArray(ai.bulletpoints) && ai.bulletpoints.length >= 4
            ? ai.bulletpoints
            : recommendation && Array.isArray(recommendation.analysis_bullets)
              ? recommendation.analysis_bullets
              : recommendation && Array.isArray(recommendation.reasons)
                ? recommendation.reasons
                : [];
        bullets = raw.map((b) => (typeof b === "string" ? b.trim() : "")).filter(Boolean).slice(0, 6);
      } else {
        bullets = buildConsensusFallbackBullets(reco);
      }
      const usedAi = hasAiBullets && ai.status === "ok";
      aiBullets.innerHTML = `<ul>${bullets.map((b) => `<li>${b}</li>`).join("")}</ul>`;
      aiRiskNotes.textContent = usedAi
        ? ""
        : t("insights_ai_fallback_consensus_note", "AI analysis was not used. Showing algorithm consensus and explanation.");
    }

    localStorage.setItem("drawLimitValue", String(drawLimit));
    localStorage.setItem("useAllDraws", useAllDraws ? "1" : "0");

    lastInsightsContext = {
      fullHistoryContext,
      reco,
      parsed,
      sumDist,
      baseline,
      topFrequency,
      omissionTop,
      oddEven,
      streaks: streaks || { hot: [], cold: [] },
      pairMatrix: pairMatrix || { matrix: {} },
    };
  } catch (error) {
    const prefix = t("error_prefix", "Error:");
    freqOutput.textContent = `${prefix} ${error.message}`;
    oddEvenOutput.textContent = `${prefix} ${error.message}`;
    historyContextOutput.textContent = `${prefix} ${error.message}`;
    aiBullets.innerHTML = `<ul><li>${prefix} ${error.message}</li></ul>`;
  } finally {
    btn.disabled = false;
    btn.textContent = originalLabel;
  }
}

function renderFreqChart(container, frequencies) {
  if (!container || !frequencies || typeof frequencies !== "object") return;
  const entries = Object.entries(frequencies)
    .map(([num, count]) => ({ num: num.padStart(2, "0"), count: Number(count) }))
    .filter((e) => e.count >= 0)
    .sort((a, b) => b.count - a.count)
    .slice(0, 12);
  const maxCount = Math.max(...entries.map((e) => e.count), 1);
  const title = document.createElement("div");
  title.className = "insights-chart-title";
  title.textContent = t("insights_freq_chart_title", "Top 12 by draw count");
  container.appendChild(title);
  entries.forEach(({ num, count }) => {
    const row = document.createElement("div");
    row.className = "insights-chart-bar-row";
    const label = document.createElement("span");
    label.className = "insights-chart-label";
    label.textContent = num;
    const track = document.createElement("div");
    track.className = "insights-chart-track";
    const fill = document.createElement("div");
    fill.className = "insights-chart-fill";
    fill.style.width = `${(count / maxCount) * 100}%`;
    const value = document.createElement("span");
    value.className = "insights-chart-value";
    value.textContent = count;
    track.appendChild(fill);
    row.appendChild(label);
    row.appendChild(track);
    row.appendChild(value);
    container.appendChild(row);
  });
}

function renderOddEvenChart(container, distribution) {
  if (!container || !Array.isArray(distribution) || distribution.length === 0) return;
  const total = distribution.reduce((s, d) => s + (d.observed_count || 0), 0) || 1;
  const maxObs = Math.max(...distribution.map((d) => d.observed_count || 0), 1);
  const title = document.createElement("div");
  title.className = "insights-chart-title";
  title.textContent = t("insights_odd_even_chart_title", "Observed odd/even ratio in draws");
  container.appendChild(title);
  distribution.forEach((d) => {
    const odd = d.odd_count != null ? d.odd_count : 0;
    const even = d.even_count != null ? d.even_count : 6 - odd;
    const count = d.observed_count || 0;
    const pct = total ? ((count / total) * 100).toFixed(1) : "0";
    const row = document.createElement("div");
    row.className = "insights-chart-bar-row";
    const label = document.createElement("span");
    label.className = "insights-chart-label";
    label.textContent = `${odd}${t("insights_odd_short", " odd")}/${even}${t("insights_even_short", " even")}`;
    const track = document.createElement("div");
    track.className = "insights-chart-track";
    const fill = document.createElement("div");
    fill.className = "insights-chart-fill insights-chart-fill--alt";
    fill.style.width = `${(count / maxObs) * 100}%`;
    const value = document.createElement("span");
    value.className = "insights-chart-value";
    value.textContent = `${count} (${pct}%)`;
    track.appendChild(fill);
    row.appendChild(label);
    row.appendChild(track);
    row.appendChild(value);
    container.appendChild(row);
  });
}

function renderAlgorithmRecommendations(container, reco) {
  container.innerHTML = "";
  if (!reco || !Array.isArray(reco.recommendations)) return;
  reco.recommendations.forEach((item) => {
    const block = document.createElement("div");
    block.className = "number-panel";
    renderMarkSixRow(block, item.name || item.algorithm_id || "Algorithm", item.numbers || []);
    const reason = document.createElement("div");
    reason.className = "muted";
    reason.textContent = item.reason || "";
    block.appendChild(reason);
    container.appendChild(block);
  });

  if (reco.final_consensus?.numbers) {
    const block = document.createElement("div");
    block.className = "number-panel";
    renderMarkSixRow(block, "Final", reco.final_consensus.numbers);
    const reason = document.createElement("div");
    reason.className = "muted";
    reason.textContent = reco.final_consensus.reason || "";
    block.appendChild(reason);
    container.appendChild(block);
  }
}

function buildNaturalBullets(recommendation, fallbackBullets) {
  if (recommendation && Array.isArray(recommendation.analysis_bullets)) {
    const cleaned = recommendation.analysis_bullets
      .map((x) => (typeof x === "string" ? x.trim() : ""))
      .filter(Boolean);
    if (cleaned.length >= 4) return cleaned.slice(0, 6);
  }

  const merged = [];
  if (recommendation && Array.isArray(recommendation.reasons)) merged.push(...recommendation.reasons);
  if (recommendation && Array.isArray(recommendation.risk_notes)) merged.push(...recommendation.risk_notes);
  if (Array.isArray(fallbackBullets)) merged.push(...fallbackBullets);

  let out = merged
    .map((x) => (typeof x === "string" ? x.trim() : ""))
    .filter(Boolean)
    .slice(0, 6);
  if (out.length < 4 && Array.isArray(fallbackBullets)) {
    out = [...out, ...fallbackBullets.map((b) => (typeof b === "string" ? b.trim() : "")).filter(Boolean)].slice(0, 6);
  }
  return out;
}

/** Return 4–6 human-language bullet points when AI is not available (consensus fallback). */
function buildConsensusFallbackBullets(reco) {
  const bullets = [
    t("insights_ai_fallback_1", "This set is the consensus of five algorithms (hot, cold, trend, balanced, weighted ensemble)."),
    t("insights_ai_fallback_2", "Recency weighting and sum-range targeting are applied to the final six numbers."),
    t("insights_ai_fallback_3", "At least one number is chosen from each zone (1–10, 11–20, 21–30, 31–40, 41–49)."),
    t("insights_ai_fallback_4", "Results are for reference only; past performance does not guarantee future outcomes."),
    t("insights_ai_fallback_5", "Consider running AI analysis with OPENROUTER_API_KEY set for personalised bullet-point explanation."),
  ];
  return bullets.slice(0, 6);
}

function renderMysticSets(container, sets) {
  if (!container || !Array.isArray(sets) || sets.length === 0) return;
  container.innerHTML = "";
  const labels = [
    t("insights_mystic_set_1_label", "Set 1 (Data-led)"),
    t("insights_mystic_set_2_label", "Set 2 (玄學-led)"),
    t("insights_mystic_set_3_label", "Set 3 (Balanced)"),
  ];
  sets.forEach((item, i) => {
    const numbers = Array.isArray(item.numbers) ? item.numbers : [];
    const explanation = typeof item.explanation === "string" ? item.explanation : "";
    const block = document.createElement("div");
    block.className = "mystic-set";
    const title = document.createElement("div");
    title.className = "mystic-set-title";
    title.textContent = labels[i] || `${t("insights_mystic_set", "Set")} ${i + 1}`;
    block.appendChild(title);
    const row = document.createElement("div");
    row.className = "number-row";
    numbers.forEach((n) => row.appendChild(makeMarkSixBall(n)));
    block.appendChild(row);
    if (explanation) {
      const explEl = document.createElement("div");
      explEl.className = "mystic-set-explanation";
      explEl.textContent = explanation;
      block.appendChild(explEl);
    }
    container.appendChild(block);
  });
}

document.getElementById("drawLimitRange").addEventListener("input", () => {
  syncDrawLimitControls("range");
});
document.getElementById("drawLimitInput").addEventListener("input", () => {
  syncDrawLimitControls("input");
});
document.getElementById("drawLimitRange").addEventListener("change", async () => {
  await loadInsightsContext();
});
document.getElementById("drawLimitInput").addEventListener("change", async () => {
  await loadInsightsContext();
});
document.getElementById("useAllDraws").addEventListener("change", async () => {
  syncDrawLimitControls("input");
  await loadInsightsContext();
});
document.getElementById("refreshHistoryBtn").addEventListener("click", async () => {
  const statusEl = document.getElementById("historyStatus");
  try {
    const data = await apiPost("/api/v1/history/lottolyzer/auto-update?pages=3", {});
    statusEl.textContent =
      data.updated_from_remote === false
        ? t("strategy_using_local", "Using local data.")
        : t("strategy_update_ok", "Latest draw data updated.");
    await loadInsightsContext();
  } catch {
    statusEl.textContent = t("strategy_update_fail", "Auto update failed, using local data.");
  }
});

document.getElementById("analyzeBtn").addEventListener("click", analyze);

/** 時辰 names in order (子=23-1, 丑=1-3, ... 亥=21-23). */
const SHI_CHEN_NAMES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"];
function getShiChenFromDate(date) {
  const hour = date.getHours();
  const idx = Math.floor(((hour + 1) % 24) / 2) % 12;
  return SHI_CHEN_NAMES[idx];
}

document.getElementById("mysticBtn").addEventListener("click", async () => {
  const mysticSetsEl = document.getElementById("mysticSets");
  const mysticStatusEl = document.getElementById("mysticStatus");
  const mysticBtn = document.getElementById("mysticBtn");
  if (!lastInsightsContext) {
    if (mysticStatusEl) mysticStatusEl.textContent = t("insights_mystic_need_analyze", "Please run 開始分析 first to load data.");
    if (mysticSetsEl) mysticSetsEl.innerHTML = "";
    return;
  }
  mysticBtn.disabled = true;
  if (mysticStatusEl) mysticStatusEl.textContent = t("loading", "Loading...");
  if (mysticSetsEl) mysticSetsEl.innerHTML = "";
  try {
    const aiModel = document.getElementById("aiModel").value;
    const { fullHistoryContext, reco, parsed, topFrequency, omissionTop, oddEven, sumDist, baseline, streaks, pairMatrix } = lastInsightsContext;
    const now = new Date();
    const requestTimeIso = now.toISOString();
    const requestShiChen = getShiChenFromDate(now);
    const birthYear = document.getElementById("mysticBirthYear")?.value?.trim();
    const birthMonth = document.getElementById("mysticBirthMonth")?.value?.trim();
    const birthDay = document.getElementById("mysticBirthDay")?.value?.trim();
    const birthShiChen = document.getElementById("mysticBirthShiChen")?.value?.trim();
    const hasBirthDate = birthYear && birthMonth && birthDay;
    const summary = {
      local_draws_summary: {
        parsed_count: parsed.parsed_count,
        top_frequency: topFrequency,
        omission_top6: omissionTop,
        odd_even: oddEven?.distribution,
        sum_distribution: sumDist?.distribution,
        hit_baseline: baseline,
      },
      full_history_context: fullHistoryContext,
      algorithm_recommendations: reco,
      hot_cold_streaks: streaks ? { hot: streaks.hot || [], cold: streaks.cold || [] } : { hot: [], cold: [] },
      pair_affinity: pairMatrix?.matrix
        ? { top_pairs: Object.entries(pairMatrix.matrix).map(([key, count]) => ({ pair: key, count })).sort((a, b) => b.count - a.count).slice(0, 20) }
        : { top_pairs: [] },
      request_time_iso: requestTimeIso,
      request_shi_chen: requestShiChen,
    };
    if (hasBirthDate) {
      summary.birth_date = { year: parseInt(birthYear, 10), month: parseInt(birthMonth, 10), day: parseInt(birthDay, 10) };
    }
    if (birthShiChen) summary.birth_shi_chen = birthShiChen;
    const payload = { model: aiModel, lang: currentLang(), task: "mystic_recommendation", summary };
    const ai = await apiPost("/api/v1/ai/explain", payload);
    if (ai.status === "ok" && Array.isArray(ai.sets) && ai.sets.length > 0) {
      renderMysticSets(mysticSetsEl, ai.sets);
      if (mysticStatusEl) mysticStatusEl.textContent = t("insights_mystic_ready", "Science & 玄學 recommendations ready.");
    } else {
      if (mysticStatusEl) mysticStatusEl.textContent = ai.message || t("insights_mystic_fail", "Could not generate mystic recommendations.");
    }
  } catch (err) {
    if (mysticStatusEl) mysticStatusEl.textContent = `${t("error_prefix", "Error:")} ${err.message}`;
  } finally {
    mysticBtn.disabled = false;
  }
});

initializeDrawLimit();
loadInsightsContext();
document.addEventListener("languageChanged", () => {
  syncDrawLimitControls("input");
});
