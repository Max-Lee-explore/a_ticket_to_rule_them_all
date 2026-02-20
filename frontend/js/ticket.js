const ticketPaging = {
  lines: [],
  page: 1,
  pageSize: 10,
};

async function calculateTicket() {
  const btn = document.getElementById("calcBtn");
  const entryType = document.getElementById("entryType").value;
  const payload = {
    entry_type: entryType,
    stake_per_line: Number(document.getElementById("stake").value),
    consecutive_draws: Number(document.getElementById("draws").value),
  };

  if (entryType === "banker") {
    payload.bankers = parseList(document.getElementById("bankers").value);
    payload.legs = parseList(document.getElementById("legs").value);
  } else {
    payload.numbers = parseList(document.getElementById("numbers").value);
  }

  const output = document.getElementById("output");
  const visual = document.getElementById("ticketVisual");
  output.textContent = `${t("loading", "Loading...")}`;
  visual.innerHTML = "";
  btn.disabled = true;
  const originalLabel = btn.textContent;
  btn.textContent = t("loading", "Loading...");
  try {
    const data = await apiPost("/api/v1/ticket/calculate", payload);
    output.textContent = formatTicketResult(data);
    initTicketPagination(data);
    renderTicketVisual(visual);
    updateTicketPager();
    localStorage.setItem("lastTicket", JSON.stringify(data));
  } catch (error) {
    output.textContent = `${t("error_prefix", "Error:")} ${error.message}`;
    clearTicketPagination();
  } finally {
    btn.disabled = false;
    btn.textContent = originalLabel;
  }
}

function formatTicketResult(data) {
  const entryTypeLabel =
    data.entry_type === "single"
      ? t("entry_single", "single")
      : data.entry_type === "multiple"
        ? t("entry_multiple", "multiple")
        : t("entry_banker", "banker");

  const previewCount = Array.isArray(data.preview_lines) ? data.preview_lines.length : 0;
  const currency = t("ticket_currency_hkd", "HKD");
  return [
    `${t("ticket_summary_title", "Calculation Summary")}`,
    `${t("ticket_summary_entry", "Entry type")}：${entryTypeLabel}`,
    `${t("ticket_summary_lines", "Number of lines")}：${data.line_count ?? 0}`,
    `${t("ticket_summary_stake", "Stake per line")}：${currency} ${data.stake_per_line ?? 0}`,
    `${t("ticket_summary_draws", "Consecutive draws")}：${data.consecutive_draws ?? 0}`,
    `${t("ticket_summary_cost_per_draw", "Cost per draw")}：${currency} ${data.cost_per_draw ?? 0}`,
    `${t("ticket_summary_total_cost", "Total cost")}：${currency} ${data.total_cost ?? 0}`,
    `${t("ticket_summary_preview", "Preview lines generated")}：${previewCount}`,
  ].join("\n");
}

function initTicketPagination(data) {
  ticketPaging.lines = Array.isArray(data.preview_lines) ? data.preview_lines : [];
  ticketPaging.page = 1;
}

function clearTicketPagination() {
  ticketPaging.lines = [];
  ticketPaging.page = 1;
  const pager = document.getElementById("ticketPager");
  if (pager) pager.hidden = true;
}

function renderTicketVisual(container) {
  if (!container) return;
  container.innerHTML = "";
  const lines = ticketPaging.lines;
  if (!lines.length) return;

  const startIdx = (ticketPaging.page - 1) * ticketPaging.pageSize;
  const endIdx = Math.min(startIdx + ticketPaging.pageSize, lines.length);
  lines.slice(startIdx, endIdx).forEach((line, idx) => {
    renderMarkSixRow(container, `Line ${startIdx + idx + 1}`, line);
  });
}

function updateTicketPager() {
  const pager = document.getElementById("ticketPager");
  const prevBtn = document.getElementById("ticketPrevBtn");
  const nextBtn = document.getElementById("ticketNextBtn");
  const pageInfo = document.getElementById("ticketPageInfo");
  const total = ticketPaging.lines.length;
  const totalPages = Math.max(1, Math.ceil(total / ticketPaging.pageSize));

  if (!total || total <= ticketPaging.pageSize) {
    pager.hidden = true;
    return;
  }

  pager.hidden = false;
  if (ticketPaging.page > totalPages) ticketPaging.page = totalPages;
  prevBtn.disabled = ticketPaging.page <= 1;
  nextBtn.disabled = ticketPaging.page >= totalPages;
  pageInfo.textContent = `${t("ticket_page", "Page")} ${ticketPaging.page} / ${totalPages}`;
}

function goTicketPage(delta) {
  const totalPages = Math.max(1, Math.ceil(ticketPaging.lines.length / ticketPaging.pageSize));
  const nextPage = ticketPaging.page + delta;
  if (nextPage < 1 || nextPage > totalPages) return;
  ticketPaging.page = nextPage;
  renderTicketVisual(document.getElementById("ticketVisual"));
  updateTicketPager();
}

document.getElementById("calcBtn").addEventListener("click", calculateTicket);
document.getElementById("ticketPrevBtn").addEventListener("click", () => goTicketPage(-1));
document.getElementById("ticketNextBtn").addEventListener("click", () => goTicketPage(1));
document.addEventListener("languageChanged", () => updateTicketPager());
