import {
  ArrowDown,
  ArrowRight,
  BellRing,
  BookOpenCheck,
  Bot,
  CalendarDays,
  Check,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HelpCircle,
  Layers3,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  UsersRound,
} from "lucide-react";

const features = [
  {
    icon: Bot,
    tone: "violet",
    title: "Campus AI assistant",
    description:
      "Ask campus-related questions and get help finding relevant information from configured campus resources.",
    label: "AI-powered",
  },
  {
    icon: BookOpenCheck,
    tone: "teal",
    title: "Study resources",
    description:
      "Keep course notes and learning support together, with AI study tools available when configured.",
    label: "Learn smarter",
  },
  {
    icon: BellRing,
    tone: "amber",
    title: "Notices & deadlines",
    description:
      "See campus announcements and upcoming dates in one place instead of searching across channels.",
    label: "Stay informed",
  },
  {
    icon: CalendarDays,
    tone: "blue",
    title: "Timetable & attendance",
    description:
      "Check your class schedule and attendance information, with QR attendance workflows in the workspace.",
    label: "Your routine",
  },
  {
    icon: ClipboardCheck,
    tone: "rose",
    title: "Assignment workflow",
    description:
      "Faculty can share assignments and students can review requirements and submit their work.",
    label: "Keep on track",
  },
  {
    icon: MessageCircle,
    tone: "green",
    title: "Helpdesk & support",
    description:
      "Raise a campus support request and follow its status from your role-specific workspace.",
    label: "Get support",
  },
];

const audiences = [
  {
    number: "01",
    icon: GraduationCap,
    tone: "student",
    title: "For students",
    description:
      "A personal starting point for the academic tasks and updates you need through the semester.",
    items: ["Attendance and timetable", "Notes and study tools", "Assignments and deadlines"],
  },
  {
    number: "02",
    icon: BookOpenCheck,
    tone: "faculty",
    title: "For faculty",
    description:
      "Keep teaching resources and class activities organized in one role-based workspace.",
    items: ["Share course resources", "Create and manage assignments", "Support student requests"],
  },
  {
    number: "03",
    icon: ShieldCheck,
    tone: "admin",
    title: "For administrators",
    description:
      "Manage campus information and help keep updates consistent across the community.",
    items: ["Publish notices and deadlines", "Oversee campus information", "Manage role-based access"],
  },
];

const steps = [
  {
    number: "01",
    icon: UsersRound,
    title: "Sign in with your role",
    description:
      "Use the account provided for your campus role. Available sections depend on your access.",
  },
  {
    number: "02",
    icon: Layers3,
    title: "Open your workspace",
    description:
      "Your home view brings together the tools and information most relevant to you.",
  },
  {
    number: "03",
    icon: Check,
    title: "Take care of campus tasks",
    description:
      "Find resources, check updates, submit work or follow up on support requests.",
  },
];

const faqs = [
  {
    question: "What is CampusMindAI?",
    answer:
      "It is a campus companion that brings learning support, campus updates and role-specific tools into one web experience.",
  },
  {
    question: "Is the information on this page live college data?",
    answer:
      "No. This project currently includes illustrative sample records. Before real campus use, the institution's approved information should be reviewed and connected.",
  },
  {
    question: "Who can use the different workspaces?",
    answer:
      "Students, faculty and administrators see different tools based on their account role. Faculty and administrator access should be provisioned appropriately.",
  },
  {
    question: "Does the AI assistant work automatically?",
    answer:
      "AI-powered actions require an AI provider key and campus resources to be configured. Without that setup, those AI actions are unavailable.",
  },
];

export default function HomePage({ settings, notices, alertsData, navigateTo, onOpenAuth }) {
  const alertCount = alertsData?.total_alerts || 0;
  const noticeCount = notices.length;

  return (
    <div className="public-home page-fade">
      <section className="landing-hero">
        <div className="landing-copy">
          <div className="landing-eyebrow">
            <span className="eyebrow-orb"><Sparkles size={14} /></span>
            CAMPUS LIFE, CONNECTED
          </div>
          <h1>
            Your campus,
            <br />
            <span className="gradient-text">all in one place.</span>
          </h1>
          <p>
            {settings?.tagline || "CampusMindAI brings campus updates, study resources and support together in one simple space."}
          </p>
          <div className="landing-actions">
            <button className="btn-primary-3d" onClick={() => onOpenAuth("login")}>
              Get started <ArrowRight size={17} />
            </button>
            <button className="btn-secondary-3d" onClick={() => navigateTo("assistant")}>
              <Bot size={17} /> Try the AI assistant
            </button>
          </div>
          <div className="landing-trust">
            <span><ShieldCheck size={15} /> Role-based campus access</span>
            <span><BookOpenCheck size={15} /> Campus resources in one place</span>
          </div>
        </div>

        <div className="landing-visual" aria-label="CampusMindAI workspace preview">
          <div className="visual-glow" />
          <div className="visual-orbit orbit-one" />
          <div className="visual-orbit orbit-two" />
          <div className="preview-window glass-panel">
            <div className="preview-topbar">
              <div className="window-dots"><i /><i /><i /></div>
              <span>CampusMindAI workspace</span>
              <span className="preview-live"><span /> Ready</span>
            </div>
            <div className="preview-content">
              <div className="preview-greeting">
                <div className="preview-avatar"><GraduationCap size={19} /></div>
                <div>
                  <small>ONE CONNECTED CAMPUS</small>
                  <strong>Everything in its place</strong>
                </div>
              </div>
              <div className="preview-feature">
                <div className="preview-icon ai"><Bot size={18} /></div>
                <div><strong>Campus AI assistant</strong><small>Explore configured campus resources</small></div>
                <ArrowRight size={16} />
              </div>
              <div className="preview-feature">
                <div className="preview-icon calendar"><CalendarDays size={18} /></div>
                <div><strong>Important updates</strong><small>{noticeCount} notices · {alertCount} active alerts</small></div>
                <ArrowRight size={16} />
              </div>
              <div className="preview-note">
                <span className="note-sparkle"><Sparkles size={14} /></span>
                <span>Illustrative sample counts; your workspace adapts to your role.</span>
              </div>
            </div>
          </div>
          <div className="floating-chip chip-top"><span className="chip-check">✓</span> One campus, connected</div>
          <div className="floating-chip chip-bottom"><span className="chip-pulse" /> Built around your role</div>
        </div>
        <button className="landing-scroll" onClick={() => navigateTo("home", "platform-features")} aria-label="Explore CampusMindAI features">
          <ArrowDown size={16} />
        </button>
      </section>

      <section id="platform-features" className="landing-section section-container">
        <div className="section-heading">
          <span className="section-tag">ONE CONNECTED EXPERIENCE</span>
          <h2>Less searching. More doing.</h2>
          <p>
            Bring the everyday academic and campus tasks you care about into one clear starting point.
          </p>
        </div>
        <div className="feature-grid">
          {features.map(({ icon: Icon, tone, title, description, label }) => (
            <article className="landing-feature-card glass-panel" key={title}>
              <div className={`landing-feature-icon ${tone}`}><Icon size={20} /></div>
              <span className="landing-feature-label">{label}</span>
              <h3>{title}</h3>
              <p>{description}</p>
              <span className="landing-feature-link">
                Designed for campus life <ArrowRight size={14} />
              </span>
            </article>
          ))}
        </div>
      </section>

      <section id="role-workspaces" className="landing-section landing-roles section-container">
        <div className="section-heading">
          <span className="section-tag">MADE FOR YOUR ROLE</span>
          <h2>The right tools for the right people.</h2>
          <p>
            CampusMindAI keeps one campus experience familiar while each role gets its own focused workspace.
          </p>
        </div>
        <div className="audience-row">
          {audiences.map(({ number, icon: Icon, tone, title, description, items }) => (
            <article className="audience-card glass-panel" key={title}>
              <span className="audience-number">{number}</span>
              <div className={`audience-icon ${tone}`}><Icon size={20} /></div>
              <h3>{title}</h3>
              <p>{description}</p>
              <ul className="audience-list">
                {items.map((item) => <li key={item}><Check size={14} />{item}</li>)}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section id="how-it-works" className="landing-section how-it-works section-container">
        <div className="section-heading">
          <span className="section-tag">SIMPLE BY DESIGN</span>
          <h2>From sign-in to sorted.</h2>
          <p>A clear path from opening your workspace to getting campus tasks done.</p>
        </div>
        <div className="steps-row">
          {steps.map(({ number, icon: Icon, title, description }, index) => (
            <article className="landing-step-card" key={number}>
              <div className="landing-step-top">
                <span className="landing-step-number">{number}</span>
                <div className="landing-step-icon"><Icon size={20} /></div>
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
              {index < steps.length - 1 && <ArrowRight className="landing-step-arrow" size={20} />}
            </article>
          ))}
        </div>
      </section>

      <section className="landing-trust-section section-container">
        <div className="trust-panel glass-panel">
          <div className="trust-panel-icon"><ShieldCheck size={25} /></div>
          <div className="trust-panel-copy">
            <span className="section-tag">BUILT WITH CLARITY</span>
            <h2>Useful tools. Clear about the data.</h2>
            <p>
              CampusMindAI uses role-based workspaces to organize campus tasks. This project currently contains
              illustrative sample notices, schedules and records—not live college information. Review and connect
              institution-approved data before relying on it for campus decisions.
            </p>
            <div className="trust-points">
              <span><ShieldCheck size={15} /> Role-based views</span>
              <span><FileText size={15} /> Resources in one place</span>
              <span><HelpCircle size={15} /> Sample data is identified</span>
            </div>
          </div>
          <div className="trust-panel-decoration"><Sparkles size={74} /></div>
        </div>
      </section>

      <section className="landing-section landing-faq section-container">
        <div className="section-heading">
          <span className="section-tag">GOOD TO KNOW</span>
          <h2>A few things you might be wondering.</h2>
        </div>
        <div className="faq-grid">
          {faqs.map(({ question, answer }) => (
            <article className="landing-faq-card" key={question}>
              <h3>{question}</h3>
              <p>{answer}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="landing-bottom-cta landing-final-cta section-container">
        <div>
          <span className="section-tag">READY WHEN YOU ARE</span>
          <h2>Make campus feel a little simpler.</h2>
          <p>Sign in to explore a workspace designed around your campus role.</p>
        </div>
        <div className="landing-final-actions">
          <button className="btn-primary-3d" onClick={() => onOpenAuth("login")}>
            Sign in <ArrowRight size={17} />
          </button>
          <button className="landing-text-link" onClick={() => onOpenAuth("register")}>
            Create an account
          </button>
        </div>
      </section>
    </div>
  );
}
