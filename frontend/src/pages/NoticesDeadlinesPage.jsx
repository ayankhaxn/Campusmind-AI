import { useState } from "react";
import { AlertTriangle, Bell, CalendarClock, Clock, Search } from "lucide-react";

export default function NoticesDeadlinesPage({ notices, deadlines }) {
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");

  const categories = ["All", "Exam Form", "Fees", "Scholarship", "Exams", "Placements", "General"];

  const filteredDeadlines = deadlines.filter((d) => {
    const matchesCat = categoryFilter === "All" || d.category === categoryFilter;
    const matchesQ =
      d.title.toLowerCase().includes(search.toLowerCase()) ||
      (d.description || "").toLowerCase().includes(search.toLowerCase());
    return matchesCat && matchesQ;
  });

  const filteredNotices = notices.filter((n) => {
    const matchesCat = categoryFilter === "All" || n.category === categoryFilter;
    const matchesQ =
      n.title.toLowerCase().includes(search.toLowerCase()) ||
      n.content.toLowerCase().includes(search.toLowerCase());
    return matchesCat && matchesQ;
  });

  return (
    <section className="section-container page-fade">
      <div className="page-title-bar">
        <div>
          <span className="section-tag">AUTOMATED DEADLINE & CIRCULAR HUB</span>
          <h1>Notices & Live Deadlines</h1>
          <p className="muted-text">
            7-day, 3-day, and 1-day automatic deadline alerts with late-fee tracking and official circulars.
          </p>
        </div>
        <div className="search-box-wrap">
          <Search size={16} />
          <input
            className="search-input"
            placeholder="Search deadlines or notices..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="filter-chips-row">
        {categories.map((cat) => (
          <button
            key={cat}
            className={`filter-chip ${categoryFilter === cat ? "active" : ""}`}
            onClick={() => setCategoryFilter(cat)}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Deadlines Countdown Section */}
      <div className="saas-card">
        <div className="card-header-row">
          <h3><CalendarClock size={18} /> Active Academic & Fee Deadlines ({filteredDeadlines.length})</h3>
        </div>
        {filteredDeadlines.length === 0 ? (
          <p className="muted-text">No deadlines match this filter.</p>
        ) : (
          <div className="grid-3">
            {filteredDeadlines.map((dl) => (
              <div key={dl.id} className={`deadline-card level-${dl.alert_level}`}>
                <div className="item-top">
                  <span className={`urgency-pill ${dl.alert_level}`}>
                    {dl.is_overdue
                      ? "OVERDUE"
                      : dl.days_remaining === 0
                      ? "DUE TODAY"
                      : dl.days_remaining === 1
                      ? "1 DAY LEFT"
                      : `${dl.days_remaining} DAYS LEFT`}
                  </span>
                  <span className="badge">{dl.category}</span>
                </div>
                <h4>{dl.title}</h4>
                <p className="muted-text">{dl.description || "Official campus deadline."}</p>
                <div className="deadline-meta">
                  <span>
                    <Clock size={13} /> Due: {new Date(dl.due_date).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}
                  </span>
                  {dl.late_fee_info && (
                    <span className="late-fee-note">
                      <AlertTriangle size={13} /> {dl.late_fee_info}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Official Notices Section */}
      <div className="saas-card">
        <div className="card-header-row">
          <h3><Bell size={18} /> Official College Notices ({filteredNotices.length})</h3>
        </div>
        {filteredNotices.length === 0 ? (
          <p className="muted-text">No notices match this filter.</p>
        ) : (
          <div className="grid-3">
            {filteredNotices.map((n) => (
              <div key={n.id} className="item-card">
                <div className="item-top">
                  <strong>{n.title}</strong>
                  <span className="badge">{n.category}</span>
                </div>
                <p className="muted-text">{n.content}</p>
                <span className="muted-xs" style={{ display: "block", marginTop: "8px" }}>
                  Published: {new Date(n.created_at).toLocaleDateString("en-IN")}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
