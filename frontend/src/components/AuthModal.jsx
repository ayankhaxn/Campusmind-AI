import { ShieldCheck, Sparkles, X } from "lucide-react";

const DEMO_ACCOUNTS = [
  { label: "Student Demo", email: "student@campusmind.ai", pass: "Student@123", role: "student" },
  { label: "Faculty Demo", email: "faculty@campusmind.ai", pass: "Faculty@123", role: "faculty" },
  { label: "Admin Demo", email: "admin@campusmind.ai", pass: "Admin@123", role: "admin" },
];
const DEMO_ACCOUNTS_ENABLED = import.meta.env.VITE_ENABLE_DEMO_ACCOUNTS === "true";

export default function AuthModal({
  open,
  onClose,
  authMode,
  setAuthMode,
  authForm,
  setAuthForm,
  authError,
  setAuthError,
  onSubmit,
  onQuickDemoLogin,
}) {
  if (!open) return null;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card saas-modal" onClick={(e) => e.stopPropagation()}>
        <div className="card-header-row">
          <div>
            <h3>{authMode === "login" ? "Sign In to CampusMind" : "Create Campus Account"}</h3>
            <p className="muted-xs">
              {authMode === "login"
                ? "Access your personalized campus workspace"
                : "Create a student account. Faculty access is assigned by an administrator."}
            </p>
          </div>
          <button className="icon-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={authMode === "login" ? "active" : ""}
            onClick={() => {
              setAuthMode("login");
              setAuthError("");
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            className={authMode === "register" ? "active" : ""}
            onClick={() => {
              setAuthMode("register");
              setAuthError("");
            }}
          >
            Sign Up
          </button>
        </div>

        {authError && <p className="error-text">{authError}</p>}

        <form className="stack-form" onSubmit={onSubmit}>
          {authMode === "register" && (
            <>
              <input
                placeholder="Full Name"
                value={authForm.full_name}
                onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })}
                required
              />
            </>
          )}

          <input
            type="email"
            placeholder="College Email"
            value={authForm.email}
            onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })}
            required
          />
          <input
            type="password"
            placeholder="Password (min 8 chars)"
            value={authForm.password}
            onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
            required
          />
          <button type="submit" className="primary-btn">
            {authMode === "login" ? "Sign In & Continue" : "Create student account"}
          </button>
        </form>

        {authMode === "login" && DEMO_ACCOUNTS_ENABLED && (
          <div className="demo-login-box">
            <div className="demo-title">
              <Sparkles size={13} /> Quick 1-Click Role Demo
            </div>
            <div className="demo-btn-row">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.role}
                  type="button"
                  className="demo-chip-btn"
                  onClick={() => onQuickDemoLogin(acc.email, acc.pass)}
                >
                  <ShieldCheck size={13} /> {acc.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
