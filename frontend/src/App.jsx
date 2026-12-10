import { useCallback, useEffect, useState } from "react";
import { apiFetch, getToken, setToken } from "./api";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import AuthModal from "./components/AuthModal";
import HomePage from "./pages/HomePage";
import ChatbotPage from "./pages/ChatbotPage";
import NoticesDeadlinesPage from "./pages/NoticesDeadlinesPage";
import DashboardPage from "./pages/DashboardPage";
import "./App.css";

const VALID_PAGES = new Set(["home", "assistant", "notices"]);

function getPageFromHash() {
  const raw = window.location.hash.replace(/^#\/?/, "").split("/")[0];
  if (raw === "dashboard") return "home";
  return VALID_PAGES.has(raw) ? raw : "home";
}

function App() {
  const [currentPage, setCurrentPage] = useState(getPageFromHash);
  const [user, setUser] = useState(null);
  const [settings, setSettings] = useState({
    college_name: "CampusMindAI",
    short_name: "CampusMindAI",
    tagline: "A smarter, simpler campus experience.",
    primary_color: "#635bff",
    accent_color: "#22c7a9",
    logo_url: null,
    support_email: "support@campusmind.ai",
  });
  const [darkMode, setDarkMode] = useState(false);
  const [toast, setToast] = useState("");

  // Public & Alert Data
  const [notices, setNotices] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [faqs, setFaqs] = useState([]);
  const [deadlines, setDeadlines] = useState([]);
  const [alertsData, setAlertsData] = useState({ total_alerts: 0, critical_count: 0, alerts: [] });

  // Auth Modal State
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student",
  });
  const [authError, setAuthError] = useState("");

  const showToast = useCallback((msg) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3500);
  }, []);

  const navigateTo = useCallback((page, sectionId = null) => {
    const target = page === "dashboard" || !VALID_PAGES.has(page) ? "home" : page;
    setCurrentPage(target);
    window.location.hash = `#/${target}`;

    if (sectionId) {
      setTimeout(() => {
        const el = document.getElementById(sectionId);
        if (el) el.scrollIntoView({ behavior: "smooth" });
      }, 80);
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, []);

  useEffect(() => {
    const onHashChange = () => setCurrentPage(getPageFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const loadPublicData = useCallback(async () => {
    try {
      const [nData, dData, fData, dlData, alData, stData] = await Promise.all([
        apiFetch("/api/notices/").catch(() => []),
        apiFetch("/api/departments/").catch(() => []),
        apiFetch("/api/faqs/").catch(() => []),
        apiFetch("/api/deadlines/").catch(() => []),
        apiFetch("/api/deadlines/alerts").catch(() => ({ total_alerts: 0, critical_count: 0, alerts: [] })),
        apiFetch("/api/settings/").catch(() => null),
      ]);
      setNotices(nData);
      setDepartments(dData);
      setFaqs(fData);
      setDeadlines(dlData);
      setAlertsData(alData);
      if (stData) setSettings(stData);
    } catch {
      // Backend offline
    }
  }, []);

  const loadCurrentUser = useCallback(async () => {
    try {
      const me = await apiFetch("/api/auth/me");
      setUser(me);
    } catch {
      setToken(null);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    loadPublicData();
    if (getToken()) {
      loadCurrentUser();
    }
  }, [loadPublicData, loadCurrentUser]);

  const handleLoginWithCredentials = async (email, password) => {
    setAuthError("");
    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      setUser(res.user);
      setAuthModalOpen(false);
      setAuthForm({ full_name: "", email: "", password: "", role: "student" });
      showToast(`Welcome, ${res.user.full_name} (${res.user.role})!`);
      loadPublicData();
      navigateTo("home");
    } catch (err) {
      setAuthError(err.message);
      showToast(err.message);
    }
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    if (authMode === "register") {
      try {
        await apiFetch("/api/auth/register", {
          method: "POST",
          body: JSON.stringify(authForm),
        });
        showToast(`Registered as ${authForm.role}! Signing you in...`);
        await handleLoginWithCredentials(authForm.email, authForm.password);
      } catch (err) {
        setAuthError(err.message);
      }
    } else {
      await handleLoginWithCredentials(authForm.email, authForm.password);
    }
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    showToast("Signed out.");
    loadPublicData();
    navigateTo("home");
  };

  const openAuth = (mode = "login") => {
    setAuthMode(mode);
    setAuthError("");
    setAuthModalOpen(true);
  };

  const themeVars = {
    "--primary": settings?.primary_color || "#2563eb",
    "--accent": settings?.accent_color || "#4f46e5",
  };

  return (
    <div
      className={`site-wrapper ${darkMode ? "dark-theme" : ""}`}
      style={themeVars}
    >
      {toast && <div className="toast-banner">{toast}</div>}

      <Navbar
        currentPage={currentPage}
        navigateTo={navigateTo}
        user={user}
        settings={settings}
        alertsData={alertsData}
        darkMode={darkMode}
        setDarkMode={setDarkMode}
        onOpenAuth={openAuth}
        onLogout={handleLogout}
      />

      <main className="main-content-area">
        {user && (
          <div className="demo-data-banner" role="note">
            <strong>DEMO DATA</strong>
            <span>
              Notices, schedules, attendance, deadlines, assignments and tickets are illustrative—not live college records.
            </span>
          </div>
        )}

        {currentPage === "home" && !user && (
          <HomePage
            settings={settings}
            notices={notices}
            alertsData={alertsData}
            navigateTo={navigateTo}
            onOpenAuth={openAuth}
          />
        )}

        {currentPage === "home" && user && (
          <DashboardPage
            user={user}
            departments={departments}
            notices={notices}
            faqs={faqs}
            deadlines={deadlines}
            settings={settings}
            onSettingsUpdated={setSettings}
            showToast={showToast}
            refreshPublic={loadPublicData}
            navigateTo={navigateTo}
          />
        )}

        {currentPage === "assistant" && (
          <ChatbotPage user={user} settings={settings} showToast={showToast} />
        )}

        {currentPage === "notices" && (
          <NoticesDeadlinesPage notices={notices} deadlines={deadlines} />
        )}

      </main>

      <Footer settings={settings} navigateTo={navigateTo} />

      <AuthModal
        open={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        authMode={authMode}
        setAuthMode={setAuthMode}
        authForm={authForm}
        setAuthForm={setAuthForm}
        authError={authError}
        setAuthError={setAuthError}
        onSubmit={handleAuthSubmit}
        onQuickDemoLogin={handleLoginWithCredentials}
      />
    </div>
  );
}

export default App;
