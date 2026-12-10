import { useEffect, useState } from "react";
import QRCode from "qrcode";
import {
  Bell,
  BookOpen,
  ClipboardList,
  Copy,
  Download,
  Flame,
  LayoutDashboard,
  QrCode,
  Sparkles,
  Square,
  Trash2,
  Upload,
} from "lucide-react";
import { API_BASE, apiFetch } from "../api";

export default function FacultyDashboard({
  user,
  departments,
  showToast,
  refreshPublic,
}) {
  const [tab, setTab] = useState("overview");
  const [notes, setNotes] = useState([]);
  const [timetables, setTimetables] = useState([]);
  const [students, setStudents] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [doubtHeatmap, setDoubtHeatmap] = useState(null);

  // Note Upload state
  const [noteForm, setNoteForm] = useState({
    title: "",
    subject: "",
    department_id: "",
    semester: 5,
    category: "Notes",
    file: null,
  });
  const [noticeForm, setNoticeForm] = useState({
    title: "",
    content: "",
    category: "Exams",
  });

  // Rotating QR state
  const [qrTimetableId, setQrTimetableId] = useState("");
  const [qrSession, setQrSession] = useState(null);
  const [qrImageUrl, setQrImageUrl] = useState("");
  const [manualAtt, setManualAtt] = useState({
    student_id: "",
    timetable_id: "",
    attendance_date: new Date().toISOString().slice(0, 10),
    status: "Present",
  });

  // AI Quiz & Assignment Maker state
  const [quizDocId, setQuizDocId] = useState("");
  const [quizTopic, setQuizTopic] = useState("");
  const [quizMode, setQuizMode] = useState("quiz");
  const [quizCount, setQuizCount] = useState(5);
  const [generatedQuiz, setGeneratedQuiz] = useState(null);
  const [quizLoading, setQuizLoading] = useState(false);

  // Assignment Scheduler & Submissions
  const [asgForm, setAsgForm] = useState({
    title: "",
    subject: "",
    description: "",
    department_id: "",
    semester: 5,
    due_date: new Date(Date.now() + 4 * 86400000).toISOString().slice(0, 16),
    max_marks: 20,
    file: null,
  });
  const [selectedAsgId, setSelectedAsgId] = useState(null);
  const [submissions, setSubmissions] = useState([]);
  const [gradeInputs, setGradeInputs] = useState({});

  useEffect(() => {
    loadFacultyData();
  }, []);

  // Poll rotating QR code every 3 seconds when active
  useEffect(() => {
    if (!qrSession || !qrSession.is_active) return;

    QRCode.toDataURL(qrSession.current_code, { width: 240, margin: 2 })
      .then(setQrImageUrl)
      .catch(() => {});

    const timer = setInterval(async () => {
      try {
        const updated = await apiFetch(`/api/attendance/qr/${qrSession.id}/current`);
        setQrSession(updated);
        const img = await QRCode.toDataURL(updated.current_code, { width: 240, margin: 2 });
        setQrImageUrl(img);
      } catch {
        setQrSession(null);
      }
    }, 3000);

    return () => clearInterval(timer);
  }, [qrSession?.id, qrSession?.is_active, qrSession?.current_code]);

  const loadFacultyData = async () => {
    const [docsData, ttData, studData, asgData, heatmapData] = await Promise.all([
      apiFetch("/api/documents/?doc_type=note").catch(() => []),
      apiFetch("/api/timetable/").catch(() => []),
      apiFetch("/api/students/admin/all").catch(() => []),
      apiFetch("/api/assignments/").catch(() => []),
      apiFetch("/api/ai-tools/doubt-heatmap").catch(() => null),
    ]);
    setNotes(docsData);
    setTimetables(ttData);
    setStudents(studData);
    setAssignments(asgData);
    setDoubtHeatmap(heatmapData);
    if (ttData.length > 0 && !qrTimetableId) {
      setQrTimetableId(String(ttData[0].id));
      setManualAtt((prev) => ({ ...prev, timetable_id: String(ttData[0].id) }));
    }
    if (studData.length > 0 && !manualAtt.student_id) {
      setManualAtt((prev) => ({ ...prev, student_id: String(studData[0].id) }));
    }
  };

  const handleUploadNote = async (e) => {
    e.preventDefault();
    if (!noteForm.file) {
      showToast("Please select a PDF or TXT file");
      return;
    }
    const fd = new FormData();
    fd.append("title", noteForm.title);
    fd.append("category", noteForm.category);
    fd.append("doc_type", "note");
    if (noteForm.subject) fd.append("subject", noteForm.subject);
    if (noteForm.department_id) fd.append("department_id", noteForm.department_id);
    if (noteForm.semester) fd.append("semester", String(noteForm.semester));
    fd.append("file", noteForm.file);

    try {
      await apiFetch("/api/documents/upload", { method: "POST", body: fd });
      showToast("Notes PDF uploaded & auto-synced to AI Chatbot!");
      setNoteForm({
        title: "",
        subject: "",
        department_id: "",
        semester: 5,
        category: "Notes",
        file: null,
      });
      loadFacultyData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleDeleteNote = async (id) => {
    try {
      await apiFetch(`/api/documents/${id}`, { method: "DELETE" });
      showToast("Note deleted");
      loadFacultyData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handlePublishNotice = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/notices/", {
        method: "POST",
        body: JSON.stringify({ ...noticeForm, is_published: true }),
      });
      setNoticeForm({ title: "", content: "", category: "Exams" });
      showToast("Notice published!");
      refreshPublic();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleStartQr = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/attendance/qr/start", {
        method: "POST",
        body: JSON.stringify({
          timetable_id: Number(qrTimetableId),
          duration_minutes: 15,
          rotation_seconds: 12,
        }),
      });
      setQrSession(res);
      showToast("Live rotating QR Attendance started!");
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleStopQr = async () => {
    if (!qrSession) return;
    try {
      await apiFetch(`/api/attendance/qr/${qrSession.id}/stop`, { method: "POST" });
      setQrSession(null);
      setQrImageUrl("");
      showToast("QR session stopped");
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleManualAttendance = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/attendance/", {
        method: "POST",
        body: JSON.stringify({
          student_id: Number(manualAtt.student_id),
          timetable_id: Number(manualAtt.timetable_id),
          attendance_date: manualAtt.attendance_date,
          status: manualAtt.status,
        }),
      });
      showToast("Attendance marked!");
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleGenerateAiQuiz = async (e) => {
    e.preventDefault();
    setQuizLoading(true);
    try {
      const res = await apiFetch("/api/ai-tools/generate-quiz", {
        method: "POST",
        body: JSON.stringify({
          document_id: quizDocId ? Number(quizDocId) : null,
          topic: quizTopic || null,
          num_questions: Number(quizCount),
          mode: quizMode,
        }),
      });
      setGeneratedQuiz(res);
    } catch (err) {
      showToast(err.message);
    } finally {
      setQuizLoading(false);
    }
  };

  const handleCreateAssignment = async (e) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("title", asgForm.title);
    fd.append("subject", asgForm.subject);
    fd.append("description", asgForm.description);
    fd.append("due_date", new Date(asgForm.due_date).toISOString());
    fd.append("max_marks", String(asgForm.max_marks));
    if (asgForm.department_id) fd.append("department_id", asgForm.department_id);
    if (asgForm.semester) fd.append("semester", String(asgForm.semester));
    if (asgForm.file) fd.append("file", asgForm.file);

    try {
      await apiFetch("/api/assignments/", { method: "POST", body: fd });
      showToast("Assignment & deadline scheduled!");
      setAsgForm({
        title: "",
        subject: "",
        description: "",
        department_id: "",
        semester: 5,
        due_date: new Date(Date.now() + 4 * 86400000).toISOString().slice(0, 16),
        max_marks: 20,
        file: null,
      });
      loadFacultyData();
      refreshPublic();
    } catch (err) {
      showToast(err.message);
    }
  };

  const loadSubmissions = async (asgId) => {
    setSelectedAsgId(asgId);
    try {
      const rows = await apiFetch(`/api/assignments/${asgId}/submissions`);
      setSubmissions(rows);
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleGradeSubmission = async (subId) => {
    const g = gradeInputs[subId] || {};
    try {
      await apiFetch(`/api/assignments/submissions/${subId}/grade`, {
        method: "PUT",
        body: JSON.stringify({
          marks: Number(g.marks || 0),
          feedback: g.feedback || "Reviewed",
          status: "Graded",
        }),
      });
      showToast("Submission graded!");
      loadSubmissions(selectedAsgId);
    } catch (err) {
      showToast(err.message);
    }
  };

  const sidebarItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "notes", label: "Auto-Sync Notes & Notices", icon: Upload },
    { id: "qr", label: "QR Code Attendance", icon: QrCode },
    { id: "assignments", label: "AI Quiz & Assignments", icon: Sparkles },
    { id: "heatmap", label: "Student Doubt Heatmap", icon: Flame },
  ];

  const maxHotspot = Math.max(
    1,
    ...(doubtHeatmap?.intent_heatmap?.map((i) => i.count) || [1])
  );

  return (
    <div className="dashboard-shell">
      <aside className="dash-sidebar">
        <div className="dash-user-card">
          <div className="dash-avatar faculty">{user.full_name?.[0]?.toUpperCase()}</div>
          <div>
            <strong>{user.full_name}</strong>
            <span className="role-tag role-faculty">Faculty</span>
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
            <span className="section-tag">FACULTY HOME</span>
            <h1>Welcome back, {user.full_name}</h1>
            <p>Your classes, teaching resources and student support workspace.</p>
          </div>
          <span className="workspace-role faculty">Faculty workspace</span>
        </div>
        {tab === "overview" && (
          <div className="page-fade">
            <div className="kpi-grid">
              <div className="kpi-card">
                <span>AI-Synced Notes</span>
                <strong>{notes.length}</strong>
                <small className="muted-xs">Auto-indexed in chatbot</small>
              </div>
              <div className="kpi-card">
                <span>Active Assignments</span>
                <strong>{assignments.length}</strong>
                <small className="muted-xs">Tracked in student deadlines</small>
              </div>
              <div className="kpi-card">
                <span>Student AI Doubts</span>
                <strong>{doubtHeatmap?.total_student_questions || 0}</strong>
                <small className="muted-xs">Analyzed in doubt heatmap</small>
              </div>
              <div className="kpi-card">
                <span>Timetable Classes</span>
                <strong>{timetables.length}</strong>
                <small className="muted-xs">Ready for QR attendance</small>
              </div>
            </div>

            <div className="grid-2">
              <div className="saas-card">
                <h3>Quick Teaching Actions</h3>
                <div className="btn-row-wrap" style={{ marginTop: "12px" }}>
                  <button className="primary-btn" onClick={() => setTab("qr")}>
                    <QrCode size={16} /> Start Live QR Attendance
                  </button>
                  <button className="small-btn" onClick={() => setTab("notes")}>
                    <Upload size={15} /> Upload Auto-Sync Notes PDF
                  </button>
                  <button className="small-btn" onClick={() => setTab("assignments")}>
                    <Sparkles size={15} /> 1-Click AI Quiz Maker
                  </button>
                </div>
              </div>

              <div className="saas-card">
                <h3>Top Student Doubt Topics</h3>
                {!doubtHeatmap || doubtHeatmap.intent_heatmap.length === 0 ? (
                  <p className="muted-text">No student chat doubts recorded yet.</p>
                ) : (
                  <div className="chart-bars">
                    {doubtHeatmap.intent_heatmap.slice(0, 5).map((item) => (
                      <div key={item.topic} className="bar-row">
                        <span className="bar-label">{item.topic}</span>
                        <div className="bar-track">
                          <div
                            className="bar-fill"
                            style={{ width: `${Math.round((item.count / maxHotspot) * 100)}%` }}
                          />
                        </div>
                        <strong>{item.count}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "notes" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><Upload size={18} /> Auto-Sync Notes Uploader (PDF/TXT)</h3>
                <p className="muted-xs" style={{ marginBottom: "12px" }}>
                  Every uploaded PDF is automatically split page-by-page and saved into the AI Chatbot memory with page citations.
                </p>
                <form className="stack-form" onSubmit={handleUploadNote}>
                  <input
                    placeholder="Notes Title (e.g. Unit 3 Deep Learning Notes)"
                    value={noteForm.title}
                    onChange={(e) => setNoteForm({ ...noteForm, title: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Subject Name (e.g. Machine Learning)"
                    value={noteForm.subject}
                    onChange={(e) => setNoteForm({ ...noteForm, subject: e.target.value })}
                    required
                  />
                  <div className="grid-2">
                    <select
                      value={noteForm.department_id}
                      onChange={(e) => setNoteForm({ ...noteForm, department_id: e.target.value })}
                    >
                      <option value="">All Departments</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>{d.code}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      min="1"
                      max="8"
                      placeholder="Semester"
                      value={noteForm.semester}
                      onChange={(e) => setNoteForm({ ...noteForm, semester: e.target.value })}
                    />
                  </div>
                  <input
                    type="file"
                    accept=".pdf,.txt,.md"
                    onChange={(e) => setNoteForm({ ...noteForm, file: e.target.files?.[0] || null })}
                    required
                  />
                  <button type="submit" className="primary-btn">Upload & Auto-Index to AI</button>
                </form>
              </div>

              <div className="saas-card">
                <h3><Bell size={18} /> Publish Class / Exam Notice</h3>
                <form className="stack-form" onSubmit={handlePublishNotice}>
                  <input
                    placeholder="Notice Title"
                    value={noticeForm.title}
                    onChange={(e) => setNoticeForm({ ...noticeForm, title: e.target.value })}
                    required
                  />
                  <select
                    value={noticeForm.category}
                    onChange={(e) => setNoticeForm({ ...noticeForm, category: e.target.value })}
                  >
                    <option value="Exams">Exams</option>
                    <option value="Notes">Notes</option>
                    <option value="Placements">Placements</option>
                    <option value="General">General</option>
                  </select>
                  <textarea
                    rows="4"
                    placeholder="Notice Details..."
                    value={noticeForm.content}
                    onChange={(e) => setNoticeForm({ ...noticeForm, content: e.target.value })}
                    required
                  />
                  <button type="submit" className="primary-btn">Publish Notice</button>
                </form>
              </div>
            </div>

            <div className="saas-card">
              <h3><BookOpen size={18} /> Uploaded Notes Library ({notes.length})</h3>
              <div className="grid-3">
                {notes.map((n) => (
                  <div key={n.id} className="item-card">
                    <div className="item-top">
                      <strong>{n.title}</strong>
                      <span className="badge">{n.page_count}p</span>
                    </div>
                    <p className="muted-xs">{n.subject || n.category} • {n.file_name || "Text"}</p>
                    <div className="btn-row-wrap" style={{ marginTop: "8px" }}>
                      <a
                        className="small-btn"
                        href={`${API_BASE}/api/documents/${n.id}/download`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <Download size={13} /> Download
                      </a>
                      {n.uploaded_by === user.id && (
                        <button className="small-btn danger" onClick={() => handleDeleteNote(n.id)}>
                          <Trash2 size={13} /> Delete
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "qr" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><QrCode size={18} /> Rotating Anti-Proxy QR Attendance</h3>
                <p className="muted-xs" style={{ marginBottom: "12px" }}>
                  QR code automatically rotates every 12 seconds so students cannot share screenshots for proxies.
                </p>
                {!qrSession ? (
                  <form className="stack-form" onSubmit={handleStartQr}>
                    <select
                      value={qrTimetableId}
                      onChange={(e) => setQrTimetableId(e.target.value)}
                      required
                    >
                      <option value="">Select Class / Subject</option>
                      {timetables.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.subject} ({t.day_of_week} {t.start_time.slice(0, 5)} • Sem {t.semester})
                        </option>
                      ))}
                    </select>
                    <button type="submit" className="primary-btn">Start Live QR Session</button>
                  </form>
                ) : (
                  <div className="qr-live-box">
                    <div className="item-top" style={{ width: "100%" }}>
                      <strong>{qrSession.subject}</strong>
                      <span className="urgency-pill warning">
                        Rotates in {qrSession.seconds_until_rotation}s
                      </span>
                    </div>
                    {qrImageUrl && <img src={qrImageUrl} alt="Attendance QR" className="qr-image" />}
                    <div className="qr-code-pill">
                      <code>{qrSession.current_code}</code>
                      <button
                        className="icon-btn"
                        title="Copy Code"
                        onClick={() => {
                          navigator.clipboard?.writeText(qrSession.current_code);
                          showToast("QR code copied!");
                        }}
                      >
                        <Copy size={14} />
                      </button>
                    </div>
                    <button className="small-btn danger" onClick={handleStopQr}>
                      <Square size={13} /> Stop QR Session
                    </button>
                  </div>
                )}
              </div>

              <div className="saas-card">
                <h3>Manual Attendance Entry</h3>
                <form className="stack-form" onSubmit={handleManualAttendance}>
                  <select
                    value={manualAtt.student_id}
                    onChange={(e) => setManualAtt({ ...manualAtt, student_id: e.target.value })}
                    required
                  >
                    <option value="">Select Student</option>
                    {students.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.full_name} ({s.enrollment_number})
                      </option>
                    ))}
                  </select>
                  <select
                    value={manualAtt.timetable_id}
                    onChange={(e) => setManualAtt({ ...manualAtt, timetable_id: e.target.value })}
                    required
                  >
                    <option value="">Select Class</option>
                    {timetables.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.subject} (Sem {t.semester})
                      </option>
                    ))}
                  </select>
                  <input
                    type="date"
                    value={manualAtt.attendance_date}
                    onChange={(e) => setManualAtt({ ...manualAtt, attendance_date: e.target.value })}
                    required
                  />
                  <select
                    value={manualAtt.status}
                    onChange={(e) => setManualAtt({ ...manualAtt, status: e.target.value })}
                  >
                    <option value="Present">Present</option>
                    <option value="Absent">Absent</option>
                    <option value="Late">Late</option>
                  </select>
                  <button type="submit" className="primary-btn">Mark Attendance</button>
                </form>
              </div>
            </div>
          </div>
        )}

        {tab === "assignments" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><Sparkles size={18} /> 1-Click AI Quiz & Assignment Maker</h3>
                <form className="stack-form" onSubmit={handleGenerateAiQuiz}>
                  <select value={quizDocId} onChange={(e) => setQuizDocId(e.target.value)}>
                    <option value="">Select Uploaded Notes PDF (optional)</option>
                    {notes.map((n) => (
                      <option key={n.id} value={n.id}>{n.title}</option>
                    ))}
                  </select>
                  <input
                    placeholder="Or enter a Topic (e.g. Transformer Self-Attention)"
                    value={quizTopic}
                    onChange={(e) => setQuizTopic(e.target.value)}
                  />
                  <div className="grid-2">
                    <select value={quizMode} onChange={(e) => setQuizMode(e.target.value)}>
                      <option value="quiz">MCQ Quiz</option>
                      <option value="assignment">Assignment Questions</option>
                    </select>
                    <input
                      type="number"
                      min="1"
                      max="15"
                      value={quizCount}
                      onChange={(e) => setQuizCount(e.target.value)}
                    />
                  </div>
                  <button type="submit" className="primary-btn" disabled={quizLoading}>
                    {quizLoading ? "Generating..." : "Generate with AI in 1 Click"}
                  </button>
                </form>

                {generatedQuiz && (
                  <div className="list-stack" style={{ marginTop: "14px" }}>
                    <strong>Generated ({generatedQuiz.mode.toUpperCase()}): {generatedQuiz.title}</strong>
                    {generatedQuiz.questions.map((q, idx) => (
                      <div key={idx} className="item-card">
                        <strong>{q.question}</strong>
                        {q.options?.length > 0 && (
                          <ul className="role-feature-list" style={{ marginTop: "6px" }}>
                            {q.options.map((o) => <li key={o}>{o}</li>)}
                          </ul>
                        )}
                        <p className="admin-reply">Answer/Rubric: {q.correct_answer}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="saas-card">
                <h3><ClipboardList size={18} /> Assignment & Deadline Scheduler</h3>
                <form className="stack-form" onSubmit={handleCreateAssignment}>
                  <input
                    placeholder="Assignment Title"
                    value={asgForm.title}
                    onChange={(e) => setAsgForm({ ...asgForm, title: e.target.value })}
                    required
                  />
                  <input
                    placeholder="Subject"
                    value={asgForm.subject}
                    onChange={(e) => setAsgForm({ ...asgForm, subject: e.target.value })}
                    required
                  />
                  <textarea
                    rows="3"
                    placeholder="Instructions..."
                    value={asgForm.description}
                    onChange={(e) => setAsgForm({ ...asgForm, description: e.target.value })}
                    required
                  />
                  <div className="grid-2">
                    <select
                      value={asgForm.department_id}
                      onChange={(e) => setAsgForm({ ...asgForm, department_id: e.target.value })}
                    >
                      <option value="">All Departments</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>{d.code}</option>
                      ))}
                    </select>
                    <input
                      type="number"
                      min="1"
                      max="8"
                      placeholder="Semester"
                      value={asgForm.semester}
                      onChange={(e) => setAsgForm({ ...asgForm, semester: e.target.value })}
                    />
                  </div>
                  <div className="grid-2">
                    <input
                      type="datetime-local"
                      value={asgForm.due_date}
                      onChange={(e) => setAsgForm({ ...asgForm, due_date: e.target.value })}
                      required
                    />
                    <input
                      type="number"
                      min="1"
                      placeholder="Max Marks"
                      value={asgForm.max_marks}
                      onChange={(e) => setAsgForm({ ...asgForm, max_marks: e.target.value })}
                    />
                  </div>
                  <input
                    type="file"
                    accept=".pdf,.txt,.docx"
                    onChange={(e) => setAsgForm({ ...asgForm, file: e.target.files?.[0] || null })}
                  />
                  <button type="submit" className="primary-btn">Publish Assignment & Start Countdown</button>
                </form>
              </div>
            </div>

            <div className="saas-card">
              <h3>Assignments & Student Submissions ({assignments.length})</h3>
              <div className="list-stack">
                {assignments.map((a) => (
                  <div key={a.id} className="item-card">
                    <div className="item-top">
                      <strong>{a.title} ({a.subject})</strong>
                      <button className="small-btn" onClick={() => loadSubmissions(a.id)}>
                        View Submissions
                      </button>
                    </div>
                    <p className="muted-xs">
                      Due: {new Date(a.due_date).toLocaleString("en-IN")} • Max Marks: {a.max_marks}
                    </p>
                  </div>
                ))}
              </div>

              {selectedAsgId && (
                <div style={{ marginTop: "16px" }}>
                  <h4>Submissions for Assignment #{selectedAsgId} ({submissions.length})</h4>
                  {submissions.length === 0 ? (
                    <p className="muted-text">No student submissions yet.</p>
                  ) : (
                    <div className="list-stack" style={{ marginTop: "10px" }}>
                      {submissions.map((sub) => (
                        <div key={sub.id} className="item-card">
                          <div className="item-top">
                            <strong>{sub.student_name} ({sub.enrollment_number})</strong>
                            <span className="badge">{sub.status} {sub.marks !== null ? `• ${sub.marks} marks` : ""}</span>
                          </div>
                          <div className="inline-upload-form">
                            <a
                              className="small-btn"
                              href={`${API_BASE}/api/assignments/submissions/${sub.id}/download`}
                              target="_blank"
                              rel="noreferrer"
                            >
                              <Download size={13} /> {sub.file_name}
                            </a>
                            <input
                              type="number"
                              placeholder="Marks"
                              style={{ maxWidth: "100px" }}
                              value={gradeInputs[sub.id]?.marks ?? sub.marks ?? ""}
                              onChange={(e) =>
                                setGradeInputs({
                                  ...gradeInputs,
                                  [sub.id]: { ...gradeInputs[sub.id], marks: e.target.value },
                                })
                              }
                            />
                            <input
                              placeholder="Feedback..."
                              value={gradeInputs[sub.id]?.feedback ?? sub.feedback ?? ""}
                              onChange={(e) =>
                                setGradeInputs({
                                  ...gradeInputs,
                                  [sub.id]: { ...gradeInputs[sub.id], feedback: e.target.value },
                                })
                              }
                            />
                            <button className="small-btn accent" onClick={() => handleGradeSubmission(sub.id)}>
                              Save Grade
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "heatmap" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><Flame size={18} /> Notes & Chapter Doubt Hotspots</h3>
                <p className="muted-xs" style={{ marginBottom: "12px" }}>
                  Shows which Notes PDFs & page numbers students ask the AI Chatbot about most frequently.
                </p>
                {!doubtHeatmap?.document_hotspots?.length ? (
                  <p className="muted-text">No PDF note citations triggered yet. Ask questions in AI Assistant to populate.</p>
                ) : (
                  <div className="chart-bars">
                    {doubtHeatmap.document_hotspots.map((item) => (
                      <div key={item.source} className="bar-row">
                        <span className="bar-label wide">{item.source}</span>
                        <div className="bar-track">
                          <div className="bar-fill orange" style={{ width: `${Math.min(100, item.count * 20)}%` }} />
                        </div>
                        <strong>{item.count}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="saas-card">
                <h3>Top Doubt Keywords</h3>
                {!doubtHeatmap?.keyword_hotspots?.length ? (
                  <p className="muted-text">No doubt keywords recorded yet.</p>
                ) : (
                  <div className="chip-wrap">
                    {doubtHeatmap.keyword_hotspots.map((k) => (
                      <span key={k.keyword} className="skill-chip matched">
                        {k.keyword} ({k.count})
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
