import { apiClient } from "../core/ApiClient.js";
import { stateManager } from "../core/StateManager.js";

function safeObject(value) {
  return value && typeof value === "object" ? value : {};
}

export class AnalyticsService {
  constructor(options = {}) {
    this.api = options?.apiClient || apiClient;
    this.stateManager = options?.stateManager || stateManager;
  }

  getActiveFileId(fallbackFileId = null) {
    if (fallbackFileId) {
      return fallbackFileId;
    }

    return this.stateManager.get("dataset.fileId", null);
  }

  async analyzeDataset(fileId = null) {
    const activeFileId = this.getActiveFileId(fileId);
    if (!activeFileId) {
      return {
        success: false,
        message: "Dataset file_id is missing. Upload first.",
        data: null
      };
    }

    let response = null;
    try {
      response = await this.api.post(`/api/analysis/analyze/${encodeURIComponent(activeFileId)}`, {});
    } catch (error) {
      return {
        success: false,
        message: `Analysis request failed: ${error?.message || "unknown error"}`,
        data: null
      };
    }

    if (!response?.success) {
      return {
        success: false,
        message: response?.message || "Analysis failed.",
        data: response?.data || null
      };
    }

    const payload = safeObject(response?.data);
    const capabilities = safeObject(payload?.capabilities);

    this.stateManager.updatePath("dataset.fileId", activeFileId);
    this.stateManager.updatePath("dataset.capabilities", capabilities);
    this.stateManager.updatePath("dataset.analysisPlan", payload?.analysis_plan || []);
    this.stateManager.updatePath("dataset.mappedColumns", payload?.mapped_columns || {});
    this.stateManager.updatePath("dataset.sourceColumns", payload?.source_columns || []);
    this.stateManager.updatePath("dataset.analysisMode", payload?.analysis_mode || "unknown");
    this.stateManager.markAnalysisComplete(true);

    return {
      success: true,
      message: payload?.message || response?.message || "Analysis completed.",
      data: payload
    };
  }

  async getDashboardData(fileId = null) {
    const activeFileId = this.getActiveFileId(fileId);
    if (!activeFileId) {
      return {
        success: false,
        message: "Dataset file_id is missing.",
        data: null
      };
    }

    let response = null;
    try {
      response = await this.api.get(`/api/analysis/dashboard-data/${encodeURIComponent(activeFileId)}`);
    } catch (error) {
      return {
        success: false,
        message: `Dashboard request failed: ${error?.message || "unknown error"}`,
        data: null
      };
    }

    if (!response?.success) {
      return {
        success: false,
        message: response?.message || "Dashboard data unavailable.",
        data: response?.data || null
      };
    }

    const payload = safeObject(response?.data);
    const dashboardData = safeObject(payload?.data);

    const capabilities = safeObject(dashboardData?.capabilities);
    if (Object.keys(capabilities).length > 0) {
      this.stateManager.updatePath("dataset.capabilities", capabilities);
    }

    return {
      success: true,
      message: payload?.message || response?.message || "Dashboard data ready.",
      data: dashboardData
    };
  }

  async getTeam4Visualization(fileId = null) {
    const activeFileId = this.getActiveFileId(fileId);
    if (!activeFileId) {
      return {
        success: false,
        message: "Dataset file_id is missing.",
        data: null
      };
    }

    let response = null;
    try {
      response = await this.api.get(`/api/analysis/team4-visualization/${encodeURIComponent(activeFileId)}`);
    } catch (error) {
      return {
        success: false,
        message: `Team4 visualization request failed: ${error?.message || "unknown error"}`,
        data: null
      };
    }

    if (!response?.success) {
      return {
        success: false,
        message: response?.message || "Team4 visualization unavailable.",
        data: response?.data || null
      };
    }

    const payload = safeObject(response?.data);

    return {
      success: true,
      message: payload?.message || response?.message || "Team4 visualization ready.",
      data: payload?.team4_visualization || {}
    };
  }

  async loadDashboardBundle(fileId = null) {
    const activeFileId = this.getActiveFileId(fileId);
    if (!activeFileId) {
      return {
        success: false,
        message: "Dataset file_id is missing.",
        data: {
          dashboard: {},
          team4: {}
        }
      };
    }

    const dashboardResult = await this.getDashboardData(activeFileId);
    const team4Result = await this.getTeam4Visualization(activeFileId);

    if (!dashboardResult?.success && !team4Result?.success) {
      return {
        success: false,
        message: dashboardResult?.message || team4Result?.message || "Unable to load dashboard bundle.",
        data: {
          dashboard: dashboardResult?.data || {},
          team4: team4Result?.data || {}
        }
      };
    }

    return {
      success: true,
      message: "Dashboard bundle loaded.",
      data: {
        dashboard: dashboardResult?.data || {},
        team4: team4Result?.data || {}
      }
    };
  }
}

export const analyticsService = new AnalyticsService();
