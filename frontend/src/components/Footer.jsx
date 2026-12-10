import { GraduationCap } from "lucide-react";

export default function Footer({ settings, navigateTo }) {
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div className="footer-brand-col">
          <div className="footer-logo">
            <GraduationCap size={20} />
            <h3>CampusMindAI</h3>
          </div>
          <p>
            {settings?.tagline || "A smarter, simpler campus experience."}
          </p>
          {settings?.support_email && (
            <p className="footer-support">Support: {settings.support_email}</p>
          )}
        </div>

        <div className="footer-col-group">
          <div className="footer-col">
            <h4>Platform</h4>
            <button onClick={() => navigateTo("home")}>Home</button>
            <button onClick={() => navigateTo("home", "how-it-works")}>How it works</button>
            <button onClick={() => navigateTo("assistant")}>AI Assistant</button>
            <button onClick={() => navigateTo("notices")}>Notices & Deadlines</button>
          </div>
        </div>
      </div>

      <div className="footer-bottom">
        <span>
          © {new Date().getFullYear()} CampusMindAI
        </span>
      </div>
    </footer>
  );
}
