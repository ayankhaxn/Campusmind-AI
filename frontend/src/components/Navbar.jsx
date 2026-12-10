import { useState } from "react";
import {
  Bell,
  Bot,
  CalendarClock,
  GraduationCap,
  Home,
  LogIn,
  LogOut,
  Menu,
  Moon,
  Sun,
  X,
} from "lucide-react";
import { API_BASE } from "../api";

export default function Navbar({
  currentPage,
  navigateTo,
  user,
  settings,
  alertsData,
  darkMode,
  setDarkMode,
  onOpenAuth,
  onLogout,
}) {
  const [bellOpen, setBellOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const alerts = alertsData?.alerts || [];
  const criticalCount = alertsData?.critical_count || 0;

  const navItems = user
    ? [
        { id: "home", label: "Home", icon: Home },
        { id: "assistant", label: "AI Assistant", icon: Bot },
        { id: "notices", label: "Notices", icon: CalendarClock },
      ]
    : [
        { id: "home", label: "Home", icon: Home },
        { id: "home", label: "Features", icon: GraduationCap, sectionId: "platform-features" },
        { id: "assistant", label: "AI Assistant", icon: Bot },
        { id: "notices", label: "Notices", icon: CalendarClock },
      ];

  const handleNavClick = (pageId, sectionId = null) => {
    navigateTo(pageId, sectionId);
    setMobileMenuOpen(false);
  };

  return (
    <header className="top-navbar">
      <div className="nav-inner">
        <div className="brand" onClick={() => handleNavClick("home")}>
          {settings?.logo_url ? (
            <img
              src={`${API_BASE}${settings.logo_url}`}
              alt={settings.short_name}
              className="brand-logo-img"
            />
          ) : (
            <div className="brand-icon">
              <GraduationCap size={22} />
            </div>
          )}
          <div>
            <h2>CampusMindAI</h2>
              <span className="brand-sub">YOUR SMART CAMPUS</span>
          </div>
        </div>

        <nav className="nav-links">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={`${item.label}-${item.id}`}
                className={`nav-link-btn ${currentPage === item.id ? "active" : ""}`}
                onClick={() => handleNavClick(item.id, item.sectionId)}
              >
                <Icon size={15} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="nav-actions">
          {/* Bell Notification Dropdown */}
          <div className="bell-wrapper">
            <button
              className="icon-pill-btn"
              title="Deadline Alerts"
              onClick={() => setBellOpen(!bellOpen)}
            >
              <Bell size={17} />
              {alerts.length > 0 && (
                <span className={`bell-badge ${criticalCount > 0 ? "critical" : ""}`}>
                  {alerts.length}
                </span>
              )}
            </button>

            {bellOpen && (
              <div className="bell-dropdown">
                <div className="bell-dropdown-header">
                  <strong>Upcoming Alerts (7d / 3d / 1d)</strong>
                  <button className="icon-btn" onClick={() => setBellOpen(false)}>
                    <X size={15} />
                  </button>
                </div>
                {alerts.length === 0 ? (
                  <p className="muted-text" style={{ padding: "12px" }}>
                    No urgent deadlines in the next 7 days.
                  </p>
                ) : (
                  <div className="bell-list">
                    {alerts.map((al) => (
                      <div
                        key={al.id}
                        className={`bell-item level-${al.alert_level}`}
                        onClick={() => {
                          setBellOpen(false);
                          navigateTo("notices");
                        }}
                      >
                        <div className="bell-item-top">
                          <span className={`urgency-pill ${al.alert_level}`}>
                            {al.is_overdue
                              ? "OVERDUE"
                              : al.days_remaining <= 1
                              ? "1 DAY LEFT"
                              : `${al.days_remaining} DAYS LEFT`}
                          </span>
                          <span className="muted-xs">{al.category}</span>
                        </div>
                        <strong>{al.title}</strong>
                        {al.late_fee_info && (
                          <span className="late-fee-note">{al.late_fee_info}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <button
            className="icon-pill-btn"
            title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
            onClick={() => setDarkMode(!darkMode)}
          >
            {darkMode ? <Sun size={17} /> : <Moon size={17} />}
          </button>

          {user ? (
            <div className="user-pill">
              <div className="user-avatar">{user.full_name?.[0]?.toUpperCase() || "U"}</div>
              <span className="user-name-hide">{user.full_name}</span>
              <span className={`role-tag role-${user.role}`}>{user.role}</span>
              <button className="icon-btn" title="Sign Out" onClick={onLogout}>
                <LogOut size={15} />
              </button>
            </div>
          ) : (
            <button className="nav-cta" onClick={() => onOpenAuth("login")}>
              <LogIn size={15} /> Sign In / Up
            </button>
          )}

          <button
            className="mobile-menu-btn"
            aria-label={mobileMenuOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="mobile-nav-drawer">
          {navItems.map((item, index) => {
            const Icon = item.icon;
            return (
              <button
                key={`${item.label}-${index}`}
                className={`mobile-nav-item ${currentPage === item.id ? "active" : ""}`}
                onClick={() => handleNavClick(item.id, item.sectionId)}
              >
                <Icon size={16} /> {item.label}
              </button>
            );
          })}
        </div>
      )}
    </header>
  );
}
