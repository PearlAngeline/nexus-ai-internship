import { Router } from "./core/Router.js";
import { stateManager } from "./core/StateManager.js";
import { Toast, toast as sharedToast } from "./components/Toast.js";
import { authService } from "./services/AuthService.js";
import { AuthView } from "./views/AuthView.js";
import { UploadView } from "./views/UploadView.js";
import { DashboardView } from "./views/DashboardView.js";
import { ChatView } from "./views/ChatView.js";
import { ReportView } from "./views/ReportView.js";

const toast = sharedToast || new Toast();
const router = new Router({ rootSelector: "#app-root", toastInstance: toast });

function initThemeToggle() {
  const currentTheme = stateManager.get("ui.theme", "cyber-dark");

  if (document?.body) {
    document.body.setAttribute("data-theme", currentTheme);
  }

  const themeToggle = document.getElementById("theme-toggle");
  if (!themeToggle) {
    return;
  }

  themeToggle.checked = currentTheme === "holo-light";

  themeToggle.addEventListener("change", (event) => {
    const enabled = Boolean(event?.target?.checked);
    const nextTheme = enabled ? "holo-light" : "cyber-dark";

    document?.body?.setAttribute("data-theme", nextTheme);
    stateManager.updatePath("ui.theme", nextTheme);

    toast.show(`Theme set to ${enabled ? "Holo-Light" : "Cyber-Dark"}.`, {
      type: "info",
      duration: 1800
    });
  });
}

function renderSessionPill(state) {
  const pill = document.getElementById("session-pill");
  if (!pill) {
    return;
  }

  const isAuthenticated = Boolean(state?.auth?.isAuthenticated);
  const fullName = state?.auth?.user?.fullName;
  const email = state?.auth?.user?.email;

  if (!isAuthenticated) {
    pill.textContent = "Not signed in";
    return;
  }

  pill.textContent = fullName || email || "Signed in";
}

function initSessionPill() {
  renderSessionPill(stateManager.getState());
  stateManager.subscribe((nextState) => {
    renderSessionPill(nextState);
  });
}

function registerRoutes() {
  router.register("/", ({ router: activeRouter, state }) => {
    const isAuthenticated = Boolean(state?.auth?.isAuthenticated);
    if (isAuthenticated) {
      return new UploadView({
        stateManager,
        router: activeRouter,
        toast
      });
    }

    return new AuthView({
      authService,
      stateManager,
      router: activeRouter,
      toast
    });
  });

  router.register("/auth", ({ router: activeRouter }) => {
    return new AuthView({
      authService,
      stateManager,
      router: activeRouter,
      toast
    });
  });

  router.register("/upload", ({ router: activeRouter }) => {
    return new UploadView({
      stateManager,
      router: activeRouter,
      toast
    });
  });

  router.register("/dashboard", ({ router: activeRouter }) => {
    return new DashboardView({
      stateManager,
      router: activeRouter,
      toast
    });
  });

  router.register("/chat", ({ router: activeRouter }) => {
    return new ChatView({
      stateManager,
      router: activeRouter,
      toast
    });
  });

  router.register("/reports", ({ router: activeRouter }) => {
    return new ReportView({
      stateManager,
      router: activeRouter,
      toast
    });
  });
}

async function bootstrap() {
  initThemeToggle();
  initSessionPill();
  registerRoutes();

  const rememberedSession =
    typeof window !== "undefined" && window.sessionStorage
      ? window.sessionStorage.getItem("nexus-authenticated") === "1"
      : false;

  if (rememberedSession) {
    const profile = await authService.getProfile();
    if (!profile?.success) {
      stateManager.clearAuthSession();
      if (typeof window !== "undefined" && window.sessionStorage) {
        window.sessionStorage.removeItem("nexus-authenticated");
      }
    }
  }

  router.init();
}

if (typeof window !== "undefined" && typeof document !== "undefined") {
  bootstrap();
}
