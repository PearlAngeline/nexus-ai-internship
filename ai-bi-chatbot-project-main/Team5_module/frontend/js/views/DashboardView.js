import { analyticsService as sharedAnalyticsService } from "../services/AnalyticsService.js";
import { reportService as sharedReportService } from "../services/ReportService.js";
import { stateManager as sharedStateManager } from "../core/StateManager.js";
import { toast as sharedToast } from "../components/Toast.js";
import { Sidebar } from "../components/Sidebar.js";

function asObject(value) {
  return value && typeof value === "object" ? value : {};
}

function asArray(value) {
  return Array.isArray(value) ? value : [];
}

function safeText(value, fallback = "") {
  return typeof value === "string" && value.trim() ? value.trim() : fallback;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatCurrency(value) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) {
    return "N/A";
  }
  return amount.toLocaleString(undefined, { style: "currency", currency: "USD", maximumFractionDigits: 2 });
}

function formatNumber(value) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    return "N/A";
  }
  return parsed.toLocaleString();
}

function firstDefined(...values) {
  for (const value of values) {
    if (value !== undefined && value !== null) {
      return value;
    }
  }
  return null;
}

export class DashboardView {
  constructor(options = {}) {
    this.router = options?.router || null;
    this.analyticsService = options?.analyticsService || sharedAnalyticsService;
    this.reportService = options?.reportService || sharedReportService;
    this.stateManager = options?.stateManager || sharedStateManager;
    this.toast = options?.toast || sharedToast;

    this.host = null;
    this.container = null;
    this.sidebar = null;
    this.unsubscribe = null;

    this.fileId = null;
    this.isBusy = false;
    this.latestData = {
      dashboard: {},
      team4: {}
    };

    this.chatMessages = [];
    this.chartInstances = [];

    this.boundClickHandler = this.handleClick.bind(this);
    this.boundSubmitHandler = this.handleSubmit.bind(this);
  }

  mount(root) {
    if (!root) {
      return () => {};
    }

    this.host = root;
    this.host.innerHTML = this.render();
    this.container = this.host.querySelector(".dashboard-view");

    const sidebarHost = this.host.querySelector("[data-sidebar-mount]");
    this.sidebar = new Sidebar({
      router: this.router,
      stateManager: this.stateManager,
      toast: this.toast
    });

    if (sidebarHost) {
      this.sidebar.mount(sidebarHost);
    }

    if (this.container) {
      this.container.addEventListener("click", this.boundClickHandler);
      this.container.addEventListener("submit", this.boundSubmitHandler);
    }

    this.unsubscribe = this.stateManager.subscribe((nextState) => {
      this.syncState(nextState);
    });

    this.syncState(this.stateManager.getState());
    this.tryAutoload();

    return () => this.unmount();
  }

  unmount() {
    if (typeof this.unsubscribe === "function") {
      this.unsubscribe();
      this.unsubscribe = null;
    }

    if (this.container) {
      this.container.removeEventListener("click", this.boundClickHandler);
      this.container.removeEventListener("submit", this.boundSubmitHandler);
      this.container = null;
    }

    if (this.sidebar) {
      this.sidebar.unmount();
      this.sidebar = null;
    }

    this.destroyCharts();
    this.host = null;
  }

  render() {
    return `
      <section class="dashboard-view dashboard-grid" aria-label="Analytics dashboard">
        <div data-sidebar-mount class="sidebar-slot"></div>

        <article class="dashboard-main glass-card">
          <header class="dashboard-head">
            <h2>Analytics Dashboard</h2>
            <p>Review summary, interactive plots, and key business insights.</p>
          </header>

          <p class="upload-status" data-dashboard-status data-variant="info">
            Upload dataset and run analysis.
          </p>

          <div class="dashboard-actions">
            <button type="button" class="auth-submit" data-run-analysis>Run Analytics</button>
            <button type="button" class="ghost-btn" data-refresh-dashboard>Refresh Dashboard</button>
            <button type="button" class="ghost-btn" data-go-report>Go to Report</button>
          </div>

          <section class="analysis-progress" data-analysis-progress hidden>
            <div class="analysis-progress-bar">
              <span data-analysis-fill style="width: 0%"></span>
            </div>
            <p data-analysis-label>Preparing analysis...</p>
          </section>

          <section class="dashboard-kpis" data-kpi-grid>
            <article class="kpi-card"><p>Total Revenue</p><strong>--</strong></article>
            <article class="kpi-card"><p>Customers</p><strong>--</strong></article>
            <article class="kpi-card"><p>Orders</p><strong>--</strong></article>
            <article class="kpi-card"><p>Avg Order Value</p><strong>--</strong></article>
          </section>

          <section class="dashboard-sections" data-dashboard-sections>
            <article class="dash-card dash-card-wide">
              <h3>Summary</h3>
              <ul class="summary-list" data-summary-list>
                <li>Run analysis to generate insights.</li>
              </ul>
            </article>

            <article class="dash-card">
              <h3>Monthly Trend</h3>
              <div class="chart-canvas-wrap">
                <canvas data-trend-chart></canvas>
              </div>
            </article>

            <article class="dash-card">
              <h3>Top 5 Products</h3>
              <div class="chart-canvas-wrap">
                <canvas data-product-chart></canvas>
              </div>
            </article>

            <article class="dash-card dash-card-wide">
              <h3>Customer Segments</h3>
              <div class="chart-canvas-wrap chart-canvas-wrap-short">
                <canvas data-segment-chart></canvas>
              </div>
            </article>
          </section>
        </article>

        <aside class="dashboard-chat glass-card" aria-label="Dashboard chat panel">
          <header>
            <h3>Quick Chat</h3>
            <p>Ask questions against analyzed dataset.</p>
          </header>

          <section class="chat-thread dashboard-chat-thread" data-chat-thread>
            <p class="chat-empty">Run analysis and ask your first question.</p>
          </section>

          <form class="chat-form" data-chat-form novalidate>
            <label>
              <span>Question</span>
              <textarea
                rows="3"
                maxlength="1200"
                data-chat-input
                placeholder="Example: Which product line performs best?"
              ></textarea>
            </label>

            <div class="chat-actions">
              <button type="submit" class="auth-submit" data-chat-send>Ask</button>
              <button type="button" class="ghost-btn" data-open-full-chat>Open Full Chat</button>
            </div>
          </form>
        </aside>
      </section>
    `;
  }

  handleClick(event) {
    const runButton = event?.target?.closest?.("[data-run-analysis]");
    if (runButton) {
      this.runPipeline({ forceAnalysis: true });
      return;
    }

    const refreshButton = event?.target?.closest?.("[data-refresh-dashboard]");
    if (refreshButton) {
      this.refreshDashboard();
      return;
    }

    const reportButton = event?.target?.closest?.("[data-go-report]");
    if (reportButton && this.router && typeof this.router.navigate === "function") {
      this.router.navigate("/reports");
      return;
    }

    const openFullChat = event?.target?.closest?.("[data-open-full-chat]");
    if (openFullChat && this.router && typeof this.router.navigate === "function") {
      this.router.navigate("/chat");
    }
  }

  handleSubmit(event) {
    const form = event?.target?.closest?.("[data-chat-form]");
    if (!form) {
      return;
    }

    event.preventDefault();

    const input = form.querySelector("[data-chat-input]");
    const question = safeText(input?.value, "");
    if (!question) {
      this.toast.show("Please enter a question.", { type: "error" });
      return;
    }

    this.askQuestion(question);
  }

  syncState(state) {
    const isAuthenticated = Boolean(state?.auth?.isAuthenticated);
    this.fileId = state?.dataset?.fileId || null;
    const analysisComplete = Boolean(state?.dataset?.analysisComplete);

    if (!isAuthenticated) {
      this.setStatus("Login required before dashboard access.", "error");
      this.setChatEnabled(false);
      return;
    }

    if (!this.fileId) {
      this.setStatus("Upload dataset first.", "error");
      this.setChatEnabled(false);
      return;
    }

    if (!analysisComplete) {
      this.setStatus("Dataset uploaded. Click Run Analytics.", "info");
      this.setChatEnabled(false);
      return;
    }

    this.setStatus("Analysis complete. Dashboard is ready.", "success");
    this.setChatEnabled(true);
  }

  async tryAutoload() {
    const isAuthenticated = Boolean(this.stateManager.get("auth.isAuthenticated", false));
    const fileId = this.stateManager.get("dataset.fileId", null);
    const pendingAnalyze = Boolean(this.stateManager.get("ui.pendingAnalyze", false));
    const analysisComplete = Boolean(this.stateManager.get("dataset.analysisComplete", false));

    if (!isAuthenticated || !fileId || this.isBusy) {
      return;
    }

    if (pendingAnalyze) {
      await this.runPipeline({ forceAnalysis: true });
      return;
    }

    if (analysisComplete) {
      await this.refreshDashboard();
    }
  }

  async runPipeline(options = {}) {
    const forceAnalysis = Boolean(options?.forceAnalysis);
    const fileId = this.fileId || this.stateManager.get("dataset.fileId", null);
    const isAuthenticated = Boolean(this.stateManager.get("auth.isAuthenticated", false));

    if (!isAuthenticated) {
      this.toast.show("Please login first.", { type: "error" });
      return;
    }

    if (!fileId) {
      this.toast.show("Upload a dataset first.", { type: "error" });
      return;
    }

    if (this.isBusy) {
      return;
    }

    this.setBusy(true);
    this.updateProgress(14, "Preparing analysis...");

    try {
      const alreadyComplete = Boolean(this.stateManager.get("dataset.analysisComplete", false));
      if (forceAnalysis || !alreadyComplete) {
        this.updateProgress(38, "Running analytics engine...");
        const analysisResult = await this.analyticsService.analyzeDataset(fileId);
        if (!analysisResult?.success) {
          this.setStatus(analysisResult?.message || "Analysis failed.", "error");
          this.toast.show(analysisResult?.message || "Analysis failed.", { type: "error" });
          this.updateProgress(0, "Analysis failed.", true);
          return;
        }
      }

      this.updateProgress(72, "Loading dashboard data...");
      const bundle = await this.analyticsService.loadDashboardBundle(fileId);

      this.latestData = {
        dashboard: asObject(bundle?.data?.dashboard),
        team4: asObject(bundle?.data?.team4)
      };

      this.renderDashboard();
      this.stateManager.updatePath("ui.pendingAnalyze", false);
      this.updateProgress(100, "Analysis complete.");

      if (bundle?.success) {
        this.setStatus("Analysis completed and dashboard loaded.", "success");
      } else {
        this.setStatus(bundle?.message || "Dashboard loaded with partial data.", "error");
      }
    } catch (error) {
      const message = `Dashboard pipeline failed: ${error?.message || "unknown error"}`;
      this.setStatus(message, "error");
      this.toast.show(message, { type: "error" });
      this.updateProgress(0, "Pipeline failed.", true);
    } finally {
      this.setBusy(false);
    }
  }

  async refreshDashboard() {
    const fileId = this.fileId || this.stateManager.get("dataset.fileId", null);
    if (!fileId || this.isBusy) {
      return;
    }

    this.setBusy(true);
    this.updateProgress(28, "Refreshing dashboard...");

    try {
      const bundle = await this.analyticsService.loadDashboardBundle(fileId);
      this.latestData = {
        dashboard: asObject(bundle?.data?.dashboard),
        team4: asObject(bundle?.data?.team4)
      };
      this.renderDashboard();
      this.updateProgress(100, "Dashboard refreshed.");

      if (bundle?.success) {
        this.setStatus("Dashboard refreshed.", "success");
      } else {
        this.setStatus(bundle?.message || "Dashboard loaded with partial data.", "error");
      }
    } catch (error) {
      this.setStatus(`Refresh failed: ${error?.message || "unknown error"}`, "error");
      this.updateProgress(0, "Refresh failed.", true);
    } finally {
      this.setBusy(false);
    }
  }

  renderDashboard() {
    const dashboard = asObject(this.latestData?.dashboard);
    const team4 = asObject(this.latestData?.team4);

    this.renderKpis(asObject(dashboard?.kpis));
    this.renderSummary(dashboard, team4);
    this.renderCharts(dashboard);
  }

  renderKpis(kpis) {
    const holder = this.container?.querySelector?.("[data-kpi-grid]");
    if (!holder) {
      return;
    }

    holder.innerHTML = `
      <article class="kpi-card"><p>Total Revenue</p><strong>${formatCurrency(kpis?.total_revenue)}</strong></article>
      <article class="kpi-card"><p>Customers</p><strong>${formatNumber(kpis?.unique_customers)}</strong></article>
      <article class="kpi-card"><p>Orders</p><strong>${formatNumber(kpis?.total_orders)}</strong></article>
      <article class="kpi-card"><p>Avg Order Value</p><strong>${formatCurrency(kpis?.average_order_value)}</strong></article>
    `;
  }

  renderSummary(dashboard, team4) {
    const summaryHolder = this.container?.querySelector?.("[data-summary-list]");
    if (!summaryHolder) {
      return;
    }

    const insights = asArray(team4?.insights).filter(Boolean);
    const categories = asArray(dashboard?.top_categories);

    const topCategoryLines = categories.slice(0, 5).map((item, index) => {
      const name = safeText(firstDefined(item?.product_category, item?.category, item?.name), "Category");
      const value = firstDefined(item?.revenue, item?.sales, item?.total, 0);
      return `${index + 1}. ${name}: ${formatCurrency(value)}`;
    });

    const summaryLines = [];
    for (const item of insights.slice(0, 5)) {
      summaryLines.push(item);
    }
    if (!summaryLines.length) {
      summaryLines.push("Insights will appear once analysis results are loaded.");
    }

    summaryHolder.innerHTML = `
      <li><strong>Summary</strong></li>
      ${summaryLines.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}
      <li><strong>Top 5 Products</strong></li>
      ${topCategoryLines.length ? topCategoryLines.map((line) => `<li>${escapeHtml(line)}</li>`).join("") : "<li>No category ranking available.</li>"}
    `;
  }

  renderCharts(dashboard) {
    const trendCanvas = this.container?.querySelector?.("[data-trend-chart]");
    const productCanvas = this.container?.querySelector?.("[data-product-chart]");
    const segmentCanvas = this.container?.querySelector?.("[data-segment-chart]");

    if (!trendCanvas || !productCanvas || !segmentCanvas) {
      return;
    }

    this.destroyCharts();

    const chartApi = typeof window !== "undefined" ? window.Chart : null;
    if (!chartApi) {
      const fallback = trendCanvas.parentElement;
      if (fallback) {
        fallback.innerHTML = "<p class=\"table-empty\">Chart library failed to load. Refresh the page.</p>";
      }
      return;
    }

    const trends = asArray(dashboard?.trends).slice(0, 12);
    const trendLabels = trends.map((item) => safeText(firstDefined(item?.period, item?.month, item?.label), "Period"));
    const trendValues = trends.map((item) => Number(firstDefined(item?.revenue, item?.value, item?.sales, 0)) || 0);

    const categories = asArray(dashboard?.top_categories).slice(0, 5);
    const categoryLabels = categories.map((item) => safeText(firstDefined(item?.product_category, item?.category, item?.name), "Category"));
    const categoryValues = categories.map((item) => Number(firstDefined(item?.revenue, item?.sales, item?.total, 0)) || 0);

    const segmentsObj = asObject(dashboard?.segments);
    const segmentEntries = Object.entries(segmentsObj).slice(0, 6);
    const segmentLabels = segmentEntries.map(([label]) => label);
    const segmentValues = segmentEntries.map(([, value]) => {
      if (typeof value === "number") {
        return value;
      }
      return Number(firstDefined(value?.count, value?.value, 0)) || 0;
    });

    const trendInstance = new chartApi(trendCanvas.getContext("2d"), {
      type: "line",
      data: {
        labels: trendLabels,
        datasets: [
          {
            label: "Revenue",
            data: trendValues,
            borderWidth: 2,
            borderColor: "#00d4c6",
            backgroundColor: "rgba(0, 212, 198, 0.16)",
            fill: true,
            tension: 0.35
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: "#9fb2d0" }, grid: { color: "rgba(255,255,255,0.06)" } },
          y: { ticks: { color: "#9fb2d0" }, grid: { color: "rgba(255,255,255,0.06)" } }
        }
      }
    });

    const categoryInstance = new chartApi(productCanvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: categoryLabels,
        datasets: [
          {
            label: "Sales",
            data: categoryValues,
            backgroundColor: ["#3fc1ff", "#27e6a4", "#ffd166", "#ff7f7f", "#b58cff"],
            borderRadius: 8
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: "#9fb2d0" }, grid: { display: false } },
          y: { ticks: { color: "#9fb2d0" }, grid: { color: "rgba(255,255,255,0.06)" } }
        }
      }
    });

    const segmentInstance = new chartApi(segmentCanvas.getContext("2d"), {
      type: "doughnut",
      data: {
        labels: segmentLabels,
        datasets: [
          {
            data: segmentValues,
            backgroundColor: ["#00d4c6", "#3fc1ff", "#ffd166", "#ff9f80", "#b58cff", "#9fe870"],
            borderWidth: 1,
            borderColor: "rgba(255,255,255,0.1)"
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            labels: { color: "#b4c2de" }
          }
        }
      }
    });

    this.chartInstances = [trendInstance, categoryInstance, segmentInstance];
  }

  destroyCharts() {
    if (!Array.isArray(this.chartInstances)) {
      this.chartInstances = [];
      return;
    }

    for (const instance of this.chartInstances) {
      try {
        instance?.destroy?.();
      } catch (_error) {
        // ignore chart cleanup exceptions
      }
    }

    this.chartInstances = [];
  }

  async askQuestion(question) {
    if (!this.fileId) {
      this.toast.show("Upload and analyze a dataset first.", { type: "error" });
      return;
    }

    const canAsk = Boolean(this.stateManager.get("dataset.analysisComplete", false));
    if (!canAsk) {
      this.toast.show("Run analytics before using chat.", { type: "error" });
      return;
    }

    const sendButton = this.container?.querySelector?.("[data-chat-send]");
    if (sendButton) {
      sendButton.disabled = true;
      sendButton.textContent = "Thinking...";
    }

    this.pushChatMessage("user", question);

    let result = { success: false, message: "Chat failed.", data: null };
    try {
      result = await this.reportService.askQuestion(this.fileId, question, { useGemini: false });
    } catch (error) {
      result = {
        success: false,
        message: `Chat failed: ${error?.message || "unknown error"}`,
        data: null
      };
    }

    if (result?.success) {
      this.pushChatMessage("assistant", safeText(result?.data?.answer, "No answer returned."));
    } else {
      this.pushChatMessage("system", safeText(result?.message, "Unable to fetch answer."));
      this.toast.show(result?.message || "Chat failed.", { type: "error" });
    }

    const chatInput = this.container?.querySelector?.("[data-chat-input]");
    if (chatInput) {
      chatInput.value = "";
    }

    if (sendButton) {
      sendButton.disabled = !canAsk;
      sendButton.textContent = "Ask";
    }
  }

  pushChatMessage(role, message) {
    this.chatMessages.push({ role, message: safeText(message, ""), at: new Date().toISOString() });
    this.renderChatThread();
  }

  renderChatThread() {
    const holder = this.container?.querySelector?.("[data-chat-thread]");
    if (!holder) {
      return;
    }

    if (!this.chatMessages.length) {
      holder.innerHTML = '<p class="chat-empty">Run analysis and ask your first question.</p>';
      return;
    }

    holder.innerHTML = this.chatMessages
      .map((entry) => {
        const label = entry?.role === "assistant" ? "AI" : entry?.role === "user" ? "You" : "System";
        return `
          <article class="chat-message chat-${escapeHtml(entry?.role || "system")}">
            <header>${escapeHtml(label)}</header>
            <p>${escapeHtml(entry?.message || "")}</p>
          </article>
        `;
      })
      .join("");

    holder.scrollTop = holder.scrollHeight;
  }

  setBusy(isBusy) {
    this.isBusy = Boolean(isBusy);

    const runButton = this.container?.querySelector?.("[data-run-analysis]");
    const refreshButton = this.container?.querySelector?.("[data-refresh-dashboard]");

    if (runButton) {
      runButton.disabled = this.isBusy;
      runButton.textContent = this.isBusy ? "Analyzing..." : "Run Analytics";
    }

    if (refreshButton) {
      refreshButton.disabled = this.isBusy;
    }
  }

  setChatEnabled(enabled) {
    const safeEnabled = Boolean(enabled);
    const input = this.container?.querySelector?.("[data-chat-input]");
    const sendButton = this.container?.querySelector?.("[data-chat-send]");

    if (input) {
      input.disabled = !safeEnabled;
    }

    if (sendButton) {
      sendButton.disabled = !safeEnabled;
    }
  }

  updateProgress(percent, label, isError = false) {
    const block = this.container?.querySelector?.("[data-analysis-progress]");
    const fill = this.container?.querySelector?.("[data-analysis-fill]");
    const text = this.container?.querySelector?.("[data-analysis-label]");

    if (!block || !fill || !text) {
      return;
    }

    if (percent <= 0 && !this.isBusy) {
      block.hidden = true;
      fill.style.width = "0%";
      text.textContent = "";
      return;
    }

    block.hidden = false;
    fill.style.width = `${Math.max(0, Math.min(100, percent))}%`;
    text.textContent = safeText(label, "Working...");

    if (isError) {
      fill.classList.add("is-error");
    } else {
      fill.classList.remove("is-error");
    }

    if (percent >= 100 && !this.isBusy) {
      if (typeof window !== "undefined") {
        window.setTimeout(() => {
          block.hidden = true;
        }, 1200);
      }
    }
  }

  setStatus(message, variant = "info") {
    const status = this.container?.querySelector?.("[data-dashboard-status]");
    if (!status) {
      return;
    }

    status.textContent = safeText(message, "Ready.");
    status.setAttribute("data-variant", variant);
  }
}
