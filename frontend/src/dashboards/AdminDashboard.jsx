import { useEffect, useState } from "react";
import {
  BarChart3,
  BookOpen,
  CalendarClock,
  Download,
  FileText,
  MessageSquareWarning,
  Palette,
  ShieldCheck,
  Trash2,
  Upload,
  Users,
} from "lucide-react";
import { API_BASE, apiFetch } from "../api";

export default function AdminDashboard({
  user,
  departments,
  notices,
  faqs,
  deadlines,
  settings,
  onSettingsUpdated,
  showToast,
  refreshPublic,
}) {
  const [tab, setTab] = useState("analytics");
  const [stats, setStats] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [chatAnalytics, setChatAnalytics] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [compFilter, setCompFilter] = useState("All");
  const [compReplies, setCompReplies] = useState({});
  const [users, setUsers] = useState([]);
  const [students, setStudents] = useState([]);
  const [timetables, setTimetables] = useState([]);
  const [documents, setDocuments] = useState([]);

  // Forms
  const [dlForm, setDlForm] = useState({
    title: "",
    description: "",
    category: "Exam Form",
    due_date: new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 16),
    late_fee_info: "",
    department_id: "",
    semester: "",
  });
  const [docForm, setDocForm] = useState({ title: "", category: "Fees", content: "", file: null });
  const [faqForm, setFaqForm] = useState({ question: "", answer: "", category: "General" });
  const [noticeForm, setNoticeForm] = useState({ title: "", content: "", category: "General" });
  const [ttForm, setTtForm] = useState({
    department_id: "",
    semester: 5,
    day_of_week: "Monday",
    subject: "",
    faculty_name: "",
    start_time: "09:30",
    end_time: "10:30",
    room: "",
  });
  const [brandForm, setBrandForm] = useState({
    college_name: settings?.college_name || "",
    short_name: settings?.short_name || "",
    tagline: settings?.tagline || "",
    primary_color: settings?.primary_color || "#635bff",
    accent_color: settings?.accent_color || "#22c7a9",
    support_email: settings?.support_email || "",
  });

  useEffect(() => {
    loadAdminData();
  }, []);

  useEffect(() => {
    if (settings) {
      setBrandForm({
        college_name: settings.college_name || "",
        short_name: settings.short_name || "",
        tagline: settings.tagline || "",
        primary_color: settings.primary_color || "#2563eb",
        accent_color: settings.accent_color || "#4f46e5",
        support_email: settings.support_email || "",
      });
    }
  }, [settings]);

  const loadAdminData = async () => {
    const [st, ov, ch, comp, usr, stud, tt, docs] = await Promise.all([
      apiFetch("/api/admin/dashboard").catch(() => null),
      apiFetch("/api/admin/analytics/overview").catch(() => null),
      apiFetch("/api/chat/admin/analytics").catch(() => null),
      apiFetch("/api/complaints/admin/all").catch(() => []),
      apiFetch("/api/admin/users").catch(() => []),
      apiFetch("/api/students/admin/all").catch(() => []),
      apiFetch("/api/timetable/").catch(() => []),
      apiFetch("/api/documents/").catch(() => []),
    ]);
    setStats(st);
    setAnalytics(ov);
    setChatAnalytics(ch);
    setComplaints(comp);
    setUsers(usr);
    setStudents(stud);
    setTimetables(tt);
    setDocuments(docs);
    if (departments.length > 0 && !ttForm.department_id) {
      setTtForm((prev) => ({ ...prev, department_id: String(departments[0].id) }));
    }
  };

  const downloadCsv = async (path, filename) => {
    try {
      const res = await apiFetch(path, { rawResponse: true });
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleCreateDeadline = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/deadlines/", {
        method: "POST",
        body: JSON.stringify({
          title: dlForm.title,
          description: dlForm.description || null,
          category: dlForm.category,
          due_date: new Date(dlForm.due_date).toISOString(),
          late_fee_info: dlForm.late_fee_info || null,
          department_id: dlForm.department_id ? Number(dlForm.department_id) : null,
          semester: dlForm.semester ? Number(dlForm.semester) : null,
        }),
      });
      showToast("Deadline published & student alerts activated!");
      setDlForm({
        title: "",
        description: "",
        category: "Exam Form",
        due_date: new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 16),
        late_fee_info: "",
        department_id: "",
        semester: "",
      });
      refreshPublic();
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleDeleteDeadline = async (id) => {
    try {
      await apiFetch(`/api/deadlines/${id}`, { method: "DELETE" });
      showToast("Deadline removed");
      refreshPublic();
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleAddKnowledgeDoc = async (e) => {
    e.preventDefault();
    try {
      if (docForm.file) {
        const fd = new FormData();
        fd.append("title", docForm.title);
        fd.append("category", docForm.category);
        fd.append("doc_type", "knowledge");
        fd.append("file", docForm.file);
        await apiFetch("/api/documents/upload", { method: "POST", body: fd });
      } else {
        await apiFetch("/api/documents/", {
          method: "POST",
          body: JSON.stringify({
            title: docForm.title,
            category: docForm.category,
            content: docForm.content,
            doc_type: "knowledge",
          }),
        });
      }
      showToast("Knowledge base updated & indexed for AI!");
      setDocForm({ title: "", category: "Fees", content: "", file: null });
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleUpdateComplaint = async (id, status) => {
    try {
      await apiFetch(`/api/complaints/admin/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          status,
          admin_response: compReplies[id] || undefined,
        }),
      });
      showToast(`Complaint #${id} updated to ${status}`);
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleUpdateUser = async (uId, patch) => {
    try {
      await apiFetch(`/api/admin/users/${uId}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      showToast("User updated!");
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleCreateTimetable = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/timetable/", {
        method: "POST",
        body: JSON.stringify({
          ...ttForm,
          department_id: Number(ttForm.department_id),
          semester: Number(ttForm.semester),
          start_time: `${ttForm.start_time}:00`,
          end_time: `${ttForm.end_time}:00`,
        }),
      });
      showToast("Timetable slot added!");
      setTtForm({ ...ttForm, subject: "", faculty_name: "", room: "" });
      loadAdminData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleSaveBranding = async (e) => {
    e.preventDefault();
    try {
      const updated = await apiFetch("/api/settings/", {
        method: "PUT",
        body: JSON.stringify(brandForm),
      });
      onSettingsUpdated(updated);
      showToast("White-label SaaS branding updated!");
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleLogoUpload = async (file) => {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const updated = await apiFetch("/api/settings/logo", { method: "POST", body: fd });
      onSettingsUpdated(updated);
      showToast("College logo uploaded!");
    } catch (err) {
      showToast(err.message);
    }
  };

  const filteredComplaints = complaints.filter(
    (c) => compFilter === "All" || c.status === compFilter
  );

  const sidebarItems = [
    { id: "analytics", label: "AI Analytics & KPIs", icon: BarChart3 },
    { id: "deadlines", label: "Deadline Manager", icon: CalendarClock },
    { id: "knowledge", label: "Master Knowledge Base", icon: BookOpen },
    { id: "complaints", label: "Complaint Center", icon: MessageSquareWarning },
    { id: "users", label: "Users & Timetable", icon: Users },
    { id: "branding", label: "SaaS White-Label", icon: Palette },
  ];

  const renderBarChart = (items, colorClass = "") => {
    if (!items || items.length === 0) {
      return <p className="muted-xs">No data recorded yet.</p>;
    }
    const maxVal = Math.max(1, ...items.map((i) => i.value));
    return (
      <div className="chart-bars">
        {items.map((item) => (
          <div key={item.label} className="bar-row">
            <span className="bar-label">{item.label}</span>
            <div className="bar-track">
              <div
                className={`bar-fill ${colorClass}`}
                style={{ width: `${Math.round((item.value / maxVal) * 100)}%` }}
              />
            </div>
            <strong>{item.value}</strong>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="dashboard-shell">
      <aside className="dash-sidebar">
        <div className="dash-user-card">
          <div className="dash-avatar admin">{user.full_name?.[0]?.toUpperCase()}</div>
          <div>
            <strong>{user.full_name}</strong>
            <span className="role-tag role-admin">Admin</span>
          </div>
        </div>
        <div className="dash-nav-list">
          {sidebarItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`dash-nav-btn ${tab === item.id ? "active" : ""}`}
                onClick={() => setTab(item.id)}
              >
                <Icon size={16} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </aside>

      <div className="dash-main">
        <div className="workspace-heading">
          <div>
            <span className="section-tag">CAMPUS ADMIN HOME</span>
            <h1>Welcome back, {user.full_name}</h1>
            <p>Manage campus information, accounts and support from one place.</p>
          </div>
          <span className="workspace-role admin">Admin workspace</span>
        </div>
        {tab === "analytics" && (
          <div className="page-fade">
            {stats && (
              <div className="kpi-grid">
                <div className="kpi-card"><span>Total Users</span><strong>{stats.total_users}</strong></div>
                <div className="kpi-card"><span>Students / Faculty</span><strong>{stats.total_students} / {stats.total_faculty}</strong></div>
                <div className="kpi-card"><span>AI Chat Queries</span><strong>{stats.total_chat_queries}</strong></div>
                <div className="kpi-card"><span>Knowledge Docs</span><strong>{stats.total_documents}</strong></div>
                <div className="kpi-card"><span>Active Deadlines</span><strong>{stats.active_deadlines}</strong></div>
                <div className="kpi-card"><span>Open Complaints</span><strong>{stats.open_complaints}</strong></div>
              </div>
            )}

            <div className="saas-card">
              <div className="card-header-row">
                <h3><ShieldCheck size={18} /> Export SaaS Reports</h3>
                <div style={{ display: "flex", gap: "10px" }}>
                  <button className="small-btn" onClick={() => downloadCsv("/api/admin/export/complaints", "complaints_report.csv")}>
                    <Download size={14} /> Complaints CSV
                  </button>
                  <button className="small-btn" onClick={() => downloadCsv("/api/admin/export/attendance", "attendance_report.csv")}>
                    <Download size={14} /> Attendance CSV
                  </button>
                </div>
              </div>
            </div>

            <div className="grid-2">
              <div className="saas-card">
                <h3>AI Chatbot Query Intents (Top Student Doubts)</h3>
                {renderBarChart(analytics?.intent_breakdown)}
              </div>
              <div className="saas-card">
                <h3>Complaint Status Breakdown</h3>
                {renderBarChart(analytics?.complaint_status_breakdown, "orange")}
              </div>
              <div className="saas-card">
                <h3>Attendance Status Breakdown</h3>
                {renderBarChart(analytics?.attendance_breakdown, "green")}
              </div>
              <div className="saas-card">
                <h3>Recent AI Queries Log</h3>
                {!chatAnalytics?.recent_queries?.length ? (
                  <p className="muted-xs">No queries yet.</p>
                ) : (
                  <div className="list-stack" style={{ maxHeight: "220px", overflowY: "auto" }}>
                    {chatAnalytics.recent_queries.slice(0, 8).map((q) => (
                      <div key={q.id} className="item-card">
                        <div className="item-top">
                          <span className="muted-xs">{q.question}</span>
                          <span className="badge">{q.intent || "general"}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "deadlines" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><CalendarClock size={18} /> Fee & Exam Deadline Manager</h3>
                <form className="stack-form" onSubmit={handleCreateDeadline}>
                  <input
                    placeholder="Deadline title (e.g. Semester exam form deadline)"
                    value={dlForm.title}
                    onChange={(e) => setDlForm({ ...dlForm, title: e.target.value })}
                    required
                  />
                  <select
                    value={dlForm.category}
                    onChange={(e) => setDlForm({ ...dlForm, category: e.target.value })}
                  >
                    <option value="Exam Form">Exam Form</option>
                    <option value="Fees">Semester Fees</option>
                    <option value="Scholarship">Scholarship</option>
                    <option value="Assignment">Assignment</option>
                    <option value="General">General</option>
                  </select>
                  <input
                    type="datetime-local"
                    value={dlForm.due_date}
                    onChange={(e) => setDlForm({ ...dlForm, due_date: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Late Fee Info (e.g. INR 500 fine after due date)"
                    value={dlForm.late_fee_info}
                    onChange={(e) => setDlForm({ ...dlForm, late_fee_info: e.target.value })}
                  />
                  <div className="grid-2">
                    <select
                      value={dlForm.department_id}
                      onChange={(e) => setDlForm({ ...dlForm, department_id: e.target.value })}
                    >
                      <option value="">All Branches</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>{d.code}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      min="1"
                      max="8"
                      placeholder="All Semesters (or 1-8)"
                      value={dlForm.semester}
                      onChange={(e) => setDlForm({ ...dlForm, semester: e.target.value })}
                    />
                  </div>
                  <textarea
                    rows="2"
                    placeholder="Details / Instructions..."
                    value={dlForm.description}
                    onChange={(e) => setDlForm({ ...dlForm, description: e.target.value })}
                  />
                  <button type="submit" className="primary-btn">Publish Deadline & Trigger Alerts</button>
                </form>
              </div>

              <div className="saas-card">
                <h3>Active Deadlines ({deadlines.length})</h3>
                <div className="list-stack">
                  {deadlines.map((dl) => (
                    <div key={dl.id} className="item-card">
                      <div className="item-top">
                        <strong>{dl.title}</strong>
                        <button className="icon-btn" onClick={() => handleDeleteDeadline(dl.id)}>
                          <Trash2 size={15} />
                        </button>
                      </div>
                      <p className="muted-xs">
                        {dl.category} • Due: {new Date(dl.due_date).toLocaleDateString("en-IN")} ({dl.days_remaining}d left)
                      </p>
                      {dl.late_fee_info && <span className="late-fee-note">{dl.late_fee_info}</span>}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === "knowledge" && (
          <div className="page-fade">
            <div className="grid-3">
              <div className="saas-card">
                <h3><Upload size={16} /> Upload Rulebook / Fee PDF</h3>
                <form className="stack-form" onSubmit={handleAddKnowledgeDoc}>
                  <input
                    placeholder="Document Title"
                    value={docForm.title}
                    onChange={(e) => setDocForm({ ...docForm, title: e.target.value })}
                    required
                  />
                  <select
                    value={docForm.category}
                    onChange={(e) => setDocForm({ ...docForm, category: e.target.value })}
                  >
                    <option value="Fees">Fees & Scholarships</option>
                    <option value="Rules">College Rulebook</option>
                    <option value="Calendar">Academic Calendar</option>
                    <option value="Exams">Exams</option>
                    <option value="General">General</option>
                  </select>
                  <input
                    type="file"
                    accept=".pdf,.txt,.md"
                    onChange={(e) => setDocForm({ ...docForm, file: e.target.files?.[0] || null })}
                  />
                  <textarea
                    rows="3"
                    placeholder="Or paste text content..."
                    value={docForm.content}
                    onChange={(e) => setDocForm({ ...docForm, content: e.target.value })}
                    required={!docForm.file}
                  />
                  <button type="submit" className="primary-btn">Index for AI Chatbot</button>
                </form>
              </div>

              <div className="saas-card">
                <h3>Add Official FAQ</h3>
                <form
                  className="stack-form"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    await apiFetch("/api/faqs/", { method: "POST", body: JSON.stringify(faqForm) });
                    setFaqForm({ question: "", answer: "", category: "General" });
                    showToast("FAQ added!");
                    refreshPublic();
                  }}
                >
                  <input placeholder="Question" value={faqForm.question} onChange={(e) => setFaqForm({ ...faqForm, question: e.target.value })} required />
                  <input placeholder="Category" value={faqForm.category} onChange={(e) => setFaqForm({ ...faqForm, category: e.target.value })} />
                  <textarea rows="3" placeholder="Answer" value={faqForm.answer} onChange={(e) => setFaqForm({ ...faqForm, answer: e.target.value })} required />
                  <button type="submit" className="primary-btn">Add FAQ</button>
                </form>
              </div>

              <div className="saas-card">
                <h3>Publish College Notice</h3>
                <form
                  className="stack-form"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    await apiFetch("/api/notices/", { method: "POST", body: JSON.stringify({ ...noticeForm, is_published: true }) });
                    setNoticeForm({ title: "", content: "", category: "General" });
                    showToast("Notice published!");
                    refreshPublic();
                  }}
                >
                  <input placeholder="Title" value={noticeForm.title} onChange={(e) => setNoticeForm({ ...noticeForm, title: e.target.value })} required />
                  <input placeholder="Category" value={noticeForm.category} onChange={(e) => setNoticeForm({ ...noticeForm, category: e.target.value })} />
                  <textarea rows="3" placeholder="Content" value={noticeForm.content} onChange={(e) => setNoticeForm({ ...noticeForm, content: e.target.value })} required />
                  <button type="submit" className="primary-btn">Publish Notice</button>
                </form>
              </div>
            </div>

            <div className="saas-card">
              <h3><FileText size={16} /> Indexed Knowledge Base ({documents.length} Docs • {faqs.length} FAQs • {notices.length} Notices)</h3>
              <div className="grid-3">
                {documents.map((d) => (
                  <div key={d.id} className="item-card">
                    <div className="item-top">
                      <strong>{d.title}</strong>
                      <button
                        className="icon-btn"
                        onClick={async () => {
                          await apiFetch(`/api/documents/${d.id}`, { method: "DELETE" });
                          showToast("Document removed");
                          loadAdminData();
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                    <p className="muted-xs">
                      {d.doc_type.toUpperCase()} • {d.category} • {d.page_count} page(s)
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "complaints" && (
          <div className="page-fade">
            <div className="saas-card">
              <div className="card-header-row">
                <h3>Complaint Resolution Center ({filteredComplaints.length})</h3>
                <select
                  className="search-input"
                  value={compFilter}
                  onChange={(e) => setCompFilter(e.target.value)}
                >
                  <option value="All">All Statuses</option>
                  <option value="Open">Open</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Resolved">Resolved</option>
                  <option value="Rejected">Rejected</option>
                </select>
              </div>
              <div className="list-stack">
                {filteredComplaints.map((c) => (
                  <div key={c.id} className="item-card">
                    <div className="item-top">
                      <strong>#{c.id} {c.subject}</strong>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <span className="badge">{c.category}</span>
                        <span className={`status-pill status-${c.status.toLowerCase().replace(" ", "-")}`}>
                          {c.status}
                        </span>
                      </div>
                    </div>
                    <p className="muted-text">{c.description}</p>
                    <div className="inline-upload-form" style={{ marginTop: "10px" }}>
                      <input
                        placeholder="Write admin response / resolution update..."
                        value={compReplies[c.id] ?? c.admin_response ?? ""}
                        onChange={(e) => setCompReplies({ ...compReplies, [c.id]: e.target.value })}
                      />
                      <button className="small-btn" onClick={() => handleUpdateComplaint(c.id, "In Progress")}>
                        In Progress
                      </button>
                      <button className="small-btn accent" onClick={() => handleUpdateComplaint(c.id, "Resolved")}>
                        Resolve
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "users" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3>User Accounts & Role Management ({users.length})</h3>
                <div className="list-stack" style={{ maxHeight: "360px", overflowY: "auto" }}>
                  {users.map((u) => (
                    <div key={u.id} className="item-card">
                      <div className="item-top">
                        <div>
                          <strong>{u.full_name}</strong>
                          <p className="muted-xs">{u.email}</p>
                        </div>
                        <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                          <select
                            value={u.role}
                            disabled={u.id === user.id}
                            onChange={(e) => handleUpdateUser(u.id, { role: e.target.value })}
                          >
                            <option value="student">student</option>
                            <option value="faculty">faculty</option>
                            <option value="admin">admin</option>
                          </select>
                          <button
                            className="small-btn"
                            disabled={u.id === user.id}
                            onClick={() => handleUpdateUser(u.id, { is_active: !u.is_active })}
                          >
                            {u.is_active ? "Active" : "Inactive"}
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="saas-card">
                <h3>Add Timetable Slot ({timetables.length} total)</h3>
                <form className="stack-form" onSubmit={handleCreateTimetable}>
                  <div className="grid-2">
                    <select
                      value={ttForm.department_id}
                      onChange={(e) => setTtForm({ ...ttForm, department_id: e.target.value })}
                      required
                    >
                      <option value="">Department</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>{d.code}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      min="1"
                      max="8"
                      value={ttForm.semester}
                      onChange={(e) => setTtForm({ ...ttForm, semester: e.target.value })}
                    />
                  </div>
                  <div className="grid-2">
                    <select
                      value={ttForm.day_of_week}
                      onChange={(e) => setTtForm({ ...ttForm, day_of_week: e.target.value })}
                    >
                      {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"].map((d) => (
                        <option key={d} value={d}>{d}</option>
                      ))}
                    </select>
                    <input
                      placeholder="Room (e.g. AI-201)"
                      value={ttForm.room}
                      onChange={(e) => setTtForm({ ...ttForm, room: e.target.value })}
                    />
                  </div>
                  <input
                    placeholder="Subject Name"
                    value={ttForm.subject}
                    onChange={(e) => setTtForm({ ...ttForm, subject: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Faculty Name"
                    value={ttForm.faculty_name}
                    onChange={(e) => setTtForm({ ...ttForm, faculty_name: e.target.value })}
                  />
                  <div className="grid-2">
                    <input type="time" value={ttForm.start_time} onChange={(e) => setTtForm({ ...ttForm, start_time: e.target.value })} required />
                    <input type="time" value={ttForm.end_time} onChange={(e) => setTtForm({ ...ttForm, end_time: e.target.value })} required />
                  </div>
                  <button type="submit" className="primary-btn">Add Timetable Slot</button>
                </form>
              </div>
            </div>

            <div className="saas-card">
              <h3>Registered Student Profiles ({students.length})</h3>
              <div className="grid-3">
                {students.map((s) => (
                  <div key={s.id} className="item-card">
                    <strong>{s.full_name}</strong>
                    <p className="muted-xs">{s.enrollment_number} • Sem {s.semester || "N/A"}</p>
                    <p className="muted-xs">{s.department_name || "No dept"} • {s.email}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "branding" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><Palette size={18} /> SaaS White-Label Branding</h3>
                <p className="muted-xs" style={{ marginBottom: "12px" }}>
                  Customize college name, logo, tagline, and theme colors — sell & deploy to any institution instantly.
                </p>
                <form className="stack-form" onSubmit={handleSaveBranding}>
                  <input
                    placeholder="College Full Name"
                    value={brandForm.college_name}
                    onChange={(e) => setBrandForm({ ...brandForm, college_name: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Campus name"
                    value={brandForm.short_name}
                    onChange={(e) => setBrandForm({ ...brandForm, short_name: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Tagline"
                    value={brandForm.tagline}
                    onChange={(e) => setBrandForm({ ...brandForm, tagline: e.target.value })}
                  />
                  <input
                    placeholder="Support Email"
                    value={brandForm.support_email}
                    onChange={(e) => setBrandForm({ ...brandForm, support_email: e.target.value })}
                  />
                  <div className="grid-2">
                    <div>
                      <label className="field-label">Primary Color</label>
                      <input
                        type="color"
                        value={brandForm.primary_color}
                        onChange={(e) => setBrandForm({ ...brandForm, primary_color: e.target.value })}
                      />
                    </div>
                    <div>
                      <label className="field-label">Accent Color</label>
                      <input
                        type="color"
                        value={brandForm.accent_color}
                        onChange={(e) => setBrandForm({ ...brandForm, accent_color: e.target.value })}
                      />
                    </div>
                  </div>
                  <button type="submit" className="primary-btn">Save White-Label Theme</button>
                </form>
              </div>

              <div className="saas-card">
                <h3>Upload Institution Logo</h3>
                {settings?.logo_url && (
                  <img
                    src={`${API_BASE}${settings.logo_url}`}
                    alt="Current Logo"
                    style={{ width: "84px", height: "84px", objectFit: "contain", marginBottom: "12px", borderRadius: "12px", border: "1px solid #e2e8f0", padding: "6px" }}
                  />
                )}
                <input
                  type="file"
                  accept=".png,.jpg,.jpeg,.svg,.webp"
                  onChange={(e) => handleLogoUpload(e.target.files?.[0])}
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
