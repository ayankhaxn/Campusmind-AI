import { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Briefcase,
  CheckCircle2,
  ClipboardList,
  Download,
  FileText,
  LayoutDashboard,
  MessageSquareWarning,
  QrCode,
  Sparkles,
  Upload,
  User,
} from "lucide-react";
import { API_BASE, apiFetch } from "../api";

export default function StudentDashboard({
  user,
  departments,
  deadlines,
  showToast,
  navigateTo,
}) {
  const [tab, setTab] = useState("overview");
  const [studentProfile, setStudentProfile] = useState(null);
  const [profileForm, setProfileForm] = useState({
    enrollment_number: "",
    department_id: "",
    semester: 1,
    phone: "",
  });
  const [timetable, setTimetable] = useState([]);
  const [attendanceSummary, setAttendanceSummary] = useState(null);
  const [qrInput, setQrInput] = useState("");
  const [qrResult, setQrResult] = useState(null);

  const [notes, setNotes] = useState([]);
  const [summaryResult, setSummaryResult] = useState(null);
  const [quizResult, setQuizResult] = useState(null);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);

  const [assignments, setAssignments] = useState([]);
  const [submissionFiles, setSubmissionFiles] = useState({});
  const [submissionRemarks, setSubmissionRemarks] = useState({});

  const [resumeJd, setResumeJd] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [resumeFile, setResumeFile] = useState(null);
  const [resumeResult, setResumeResult] = useState(null);
  const [resumeLoading, setResumeLoading] = useState(false);

  const [complaints, setComplaints] = useState([]);
  const [complaintForm, setComplaintForm] = useState({
    subject: "",
    description: "",
    category: "Hostel",
  });

  useEffect(() => {
    loadAllStudentData();
  }, []);

  const loadAllStudentData = async () => {
    try {
      const prof = await apiFetch("/api/students/me");
      setStudentProfile(prof);
      setProfileForm({
        enrollment_number: prof.enrollment_number || "",
        department_id: prof.department_id || "",
        semester: prof.semester || 1,
        phone: prof.phone || "",
      });
      const [tt, att] = await Promise.all([
        apiFetch("/api/timetable/my").catch(() => []),
        apiFetch("/api/attendance/my/summary").catch(() => null),
      ]);
      setTimetable(tt);
      setAttendanceSummary(att);
    } catch {
      setStudentProfile(null);
    }

    const [notesData, asgData, compData] = await Promise.all([
      apiFetch("/api/documents/?doc_type=note").catch(() => []),
      apiFetch("/api/assignments/").catch(() => []),
      apiFetch("/api/complaints/my").catch(() => []),
    ]);
    setNotes(notesData);
    setAssignments(asgData);
    setComplaints(compData);
  };

  const saveStudentProfile = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        enrollment_number: profileForm.enrollment_number,
        department_id: profileForm.department_id ? Number(profileForm.department_id) : null,
        semester: Number(profileForm.semester),
        phone: profileForm.phone || null,
      };
      const saved = await apiFetch("/api/students/me", {
        method: studentProfile ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      setStudentProfile(saved);
      showToast("Student profile saved!");
      loadAllStudentData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleScanQr = async (e) => {
    e.preventDefault();
    if (!qrInput.trim()) return;
    try {
      const res = await apiFetch("/api/attendance/qr/scan", {
        method: "POST",
        body: JSON.stringify({ code: qrInput.trim() }),
      });
      setQrResult(res);
      setQrInput("");
      showToast(res.message);
      loadAllStudentData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleSummarizeNote = async (docId) => {
    setAiLoading(true);
    setQuizResult(null);
    try {
      const res = await apiFetch("/api/ai-tools/summarize", {
        method: "POST",
        body: JSON.stringify({ document_id: docId }),
      });
      setSummaryResult(res);
    } catch (err) {
      showToast(err.message);
    } finally {
      setAiLoading(false);
    }
  };

  const handleGenerateQuiz = async (docId) => {
    setAiLoading(true);
    setSummaryResult(null);
    setSelectedAnswers({});
    setQuizSubmitted(false);
    try {
      const res = await apiFetch("/api/ai-tools/generate-quiz", {
        method: "POST",
        body: JSON.stringify({ document_id: docId, num_questions: 5, mode: "quiz" }),
      });
      setQuizResult(res);
    } catch (err) {
      showToast(err.message);
    } finally {
      setAiLoading(false);
    }
  };

  const handleAssignmentSubmit = async (e, assignmentId) => {
    e.preventDefault();
    const file = submissionFiles[assignmentId];
    if (!file) {
      showToast("Please choose a file to upload.");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    if (submissionRemarks[assignmentId]) {
      formData.append("remarks", submissionRemarks[assignmentId]);
    }
    try {
      await apiFetch(`/api/assignments/${assignmentId}/submit`, {
        method: "POST",
        body: formData,
      });
      showToast("Assignment submitted successfully!");
      loadAllStudentData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const handleResumeMatch = async (e) => {
    e.preventDefault();
    setResumeLoading(true);
    try {
      const fd = new FormData();
      fd.append("job_description", resumeJd);
      if (resumeText.trim()) fd.append("resume_text", resumeText);
      if (resumeFile) fd.append("resume_file", resumeFile);

      const res = await apiFetch("/api/ai-tools/resume-match", {
        method: "POST",
        body: fd,
      });
      setResumeResult(res);
    } catch (err) {
      showToast(err.message);
    } finally {
      setResumeLoading(false);
    }
  };

  const submitComplaint = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/complaints/", {
        method: "POST",
        body: JSON.stringify(complaintForm),
      });
      setComplaintForm({ subject: "", description: "", category: "Hostel" });
      showToast("Complaint ticket raised!");
      loadAllStudentData();
    } catch (err) {
      showToast(err.message);
    }
  };

  const quizScore = quizResult
    ? quizResult.questions.reduce(
        (acc, q, idx) => (selectedAnswers[idx] === q.correct_answer ? acc + 1 : acc),
        0
      )
    : 0;

  const sidebarItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "attendance", label: "Attendance & QR", icon: QrCode },
    { id: "notes", label: "Notes & AI Booster", icon: Sparkles },
    { id: "assignments", label: "Assignments", icon: ClipboardList },
    { id: "resume", label: "AI Resume Matcher", icon: Briefcase },
    { id: "complaints", label: "Helpdesk & Profile", icon: MessageSquareWarning },
  ];

  return (
    <div className="dashboard-shell">
      <aside className="dash-sidebar">
        <div className="dash-user-card">
          <div className="dash-avatar">{user.full_name?.[0]?.toUpperCase()}</div>
          <div>
            <strong>{user.full_name}</strong>
            <span className="role-tag role-student">Student</span>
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
        <div className="dash-sidebar-footer">
          <button className="small-btn" style={{ width: "100%" }} onClick={() => navigateTo("assistant")}>
            Ask AI Chatbot
          </button>
        </div>
      </aside>

      <div className="dash-main">
        <div className="workspace-heading">
          <div>
            <span className="section-tag">STUDENT HOME</span>
            <h1>Welcome back, {user.full_name}</h1>
            <p>Your classes, study tools and campus updates in one place.</p>
          </div>
          <span className="workspace-role student">Student workspace</span>
        </div>
        {!studentProfile && (
          <div className="alert-inline-banner warning">
            <AlertTriangle size={16} />
            <span>
              Complete your Student Profile (Enrollment, Department & Semester) to unlock personalized Timetable, Attendance & Assignments.
            </span>
            <button className="small-btn" onClick={() => setTab("complaints")}>
              Setup Profile
            </button>
          </div>
        )}

        {tab === "overview" && (
          <div className="page-fade">
            <div className="kpi-grid">
              <div className="kpi-card">
                <span>Overall Attendance</span>
                <strong>{attendanceSummary ? `${attendanceSummary.attendance_percentage}%` : "—"}</strong>
                <small className="muted-xs">
                  {attendanceSummary
                    ? attendanceSummary.attendance_percentage >= 75
                      ? `Safe bunks: ${attendanceSummary.safe_bunks_available}`
                      : `Need ${attendanceSummary.classes_needed_for_75} classes for 75%`
                    : "No records yet"}
                </small>
              </div>
              <div className="kpi-card">
                <span>Upcoming Deadlines</span>
                <strong>{deadlines.length}</strong>
                <small className="muted-xs">Tracked fee & exam dates</small>
              </div>
              <div className="kpi-card">
                <span>Assignments</span>
                <strong>{assignments.length}</strong>
                <small className="muted-xs">
                  {assignments.filter((a) => !a.my_submission).length} pending submission
                </small>
              </div>
              <div className="kpi-card">
                <span>My Tickets</span>
                <strong>{complaints.length}</strong>
                <small className="muted-xs">
                  {complaints.filter((c) => c.status !== "Resolved").length} open
                </small>
              </div>
            </div>

            <div className="grid-2">
              <div className="saas-card">
                <div className="card-header-row">
                  <h3>Urgent Deadlines</h3>
                  <button className="small-btn" onClick={() => navigateTo("notices")}>View All</button>
                </div>
                {deadlines.length === 0 ? (
                  <p className="muted-text">No active deadlines.</p>
                ) : (
                  <div className="list-stack">
                    {deadlines.slice(0, 4).map((dl) => (
                      <div key={dl.id} className={`item-card level-border-${dl.alert_level}`}>
                        <div className="item-top">
                          <strong>{dl.title}</strong>
                          <span className={`urgency-pill ${dl.alert_level}`}>
                            {dl.is_overdue ? "OVERDUE" : `${dl.days_remaining}d left`}
                          </span>
                        </div>
                        <p className="muted-xs">
                          Due: {new Date(dl.due_date).toLocaleDateString("en-IN")}
                          {dl.late_fee_info ? ` • ${dl.late_fee_info}` : ""}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="saas-card">
                <h3>My Semester Timetable</h3>
                {timetable.length === 0 ? (
                  <p className="muted-text">No timetable entries found for your department/semester.</p>
                ) : (
                  <div className="list-stack">
                    {timetable.map((t) => (
                      <div key={t.id} className="item-card">
                        <div className="item-top">
                          <strong>{t.day_of_week} — {t.subject}</strong>
                          <span className="badge">{t.start_time.slice(0, 5)} - {t.end_time.slice(0, 5)}</span>
                        </div>
                        <p className="muted-xs">Faculty: {t.faculty_name || "TBA"} • Room: {t.room || "TBA"}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "attendance" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><QrCode size={18} /> Mark QR Attendance</h3>
                <p className="muted-text" style={{ marginBottom: "12px" }}>
                  Enter or paste the live rotating QR code shown by your Faculty in class (rotates every ~12 seconds to prevent proxies).
                </p>
                <form className="stack-form" onSubmit={handleScanQr}>
                  <input
                    placeholder="e.g. CMQR-1-123456-ABCDEF1234"
                    value={qrInput}
                    onChange={(e) => setQrInput(e.target.value)}
                    required
                  />
                  <button type="submit" className="primary-btn">Verify & Mark Present</button>
                </form>
                {qrResult && (
                  <div className="alert-inline-banner success" style={{ marginTop: "12px" }}>
                    <CheckCircle2 size={16} />
                    <span>{qrResult.message} — {qrResult.subject} ({qrResult.status})</span>
                  </div>
                )}
              </div>

              <div className="saas-card">
                <h3>75% Attendance & Bunk Calculator</h3>
                {!attendanceSummary ? (
                  <p className="muted-text">No attendance records available yet.</p>
                ) : (
                  <div>
                    <div className="kpi-mini">
                      <strong>{attendanceSummary.attendance_percentage}%</strong>
                      <span>
                        ({attendanceSummary.present + attendanceSummary.late} attended / {attendanceSummary.total_classes} total)
                      </span>
                    </div>
                    <div className={`bunk-box ${attendanceSummary.attendance_percentage >= 75 ? "safe" : "danger"}`}>
                      {attendanceSummary.attendance_percentage >= 75 ? (
                        <>
                          <strong>Safe Zone! You can bunk up to {attendanceSummary.safe_bunks_available} upcoming class(es)</strong>
                          <p className="muted-xs">And still stay at or above your institution's required attendance criteria.</p>
                        </>
                      ) : (
                        <>
                          <strong>Action Needed: Attend {attendanceSummary.classes_needed_for_75} consecutive class(es)</strong>
                          <p className="muted-xs">To recover from {attendanceSummary.attendance_percentage}% back up to 75%.</p>
                        </>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {attendanceSummary?.subject_wise?.length > 0 && (
              <div className="saas-card">
                <h3>Subject-Wise Bunk Breakdown</h3>
                <div className="grid-3">
                  {attendanceSummary.subject_wise.map((s) => (
                    <div key={s.subject} className="item-card">
                      <div className="item-top">
                        <strong>{s.subject}</strong>
                        <span className="badge">{s.attendance_percentage}%</span>
                      </div>
                      <p className="muted-xs">
                        Present: {s.present + s.late}/{s.total_classes}
                      </p>
                      <p className="bunk-subtext">
                        {s.attendance_percentage >= 75
                          ? `Safe bunks available: ${s.safe_bunks_available}`
                          : `Need ${s.classes_needed_for_75} more classes for 75%`}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "notes" && (
          <div className="page-fade">
            <div className="saas-card">
              <div className="card-header-row">
                <h3><BookOpen size={18} /> Digital Notes & AI Study Booster</h3>
                <span className="badge">{notes.length} Notes Indexed in AI</span>
              </div>
              {notes.length === 0 ? (
                <p className="muted-text">No faculty notes uploaded yet.</p>
              ) : (
                <div className="grid-2">
                  {notes.map((n) => (
                    <div key={n.id} className="item-card">
                      <div className="item-top">
                        <strong>{n.title}</strong>
                        <span className="badge">{n.subject || n.category}</span>
                      </div>
                      <p className="muted-xs">
                        {n.file_name || "Text Note"} • {n.page_count} page(s)
                      </p>
                      <div className="btn-row-wrap" style={{ marginTop: "10px" }}>
                        <a
                          className="small-btn"
                          href={`${API_BASE}/api/documents/${n.id}/download`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <Download size={13} /> Download
                        </a>
                        <button className="small-btn" onClick={() => handleSummarizeNote(n.id)}>
                          <FileText size={13} /> 1-Click Summary
                        </button>
                        <button className="small-btn accent" onClick={() => handleGenerateQuiz(n.id)}>
                          <Sparkles size={13} /> Practice Quiz
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {aiLoading && (
              <div className="saas-card">
                <p className="muted-text">AI Study Booster is generating your study material...</p>
              </div>
            )}

            {summaryResult && (
              <div className="saas-card">
                <h3>AI Summary: {summaryResult.title}</h3>
                <pre className="ai-text-block">{summaryResult.summary}</pre>
              </div>
            )}

            {quizResult && (
              <div className="saas-card">
                <div className="card-header-row">
                  <h3>Practice MCQ Quiz: {quizResult.title}</h3>
                  {quizSubmitted && (
                    <span className="badge">
                      Score: {quizScore} / {quizResult.questions.length}
                    </span>
                  )}
                </div>
                <div className="list-stack">
                  {quizResult.questions.map((q, idx) => (
                    <div key={idx} className="item-card">
                      <strong>{q.question}</strong>
                      <div className="quiz-options">
                        {q.options.map((opt) => {
                          const isSelected = selectedAnswers[idx] === opt;
                          const isCorrect = quizSubmitted && opt === q.correct_answer;
                          const isWrong = quizSubmitted && isSelected && opt !== q.correct_answer;
                          return (
                            <button
                              key={opt}
                              type="button"
                              className={`quiz-opt ${isSelected ? "selected" : ""} ${
                                isCorrect ? "correct" : ""
                              } ${isWrong ? "wrong" : ""}`}
                              onClick={() =>
                                !quizSubmitted &&
                                setSelectedAnswers({ ...selectedAnswers, [idx]: opt })
                              }
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                      {quizSubmitted && q.explanation && (
                        <p className="muted-xs" style={{ marginTop: "6px" }}>
                          Answer: <strong>{q.correct_answer}</strong> — {q.explanation}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
                {!quizSubmitted && (
                  <button
                    className="primary-btn"
                    style={{ marginTop: "14px" }}
                    onClick={() => setQuizSubmitted(true)}
                  >
                    Check My Score
                  </button>
                )}
              </div>
            )}
          </div>
        )}

        {tab === "assignments" && (
          <div className="page-fade">
            <div className="saas-card">
              <h3><ClipboardList size={18} /> Assignments & Online Submission</h3>
              {assignments.length === 0 ? (
                <p className="muted-text">No assignments posted yet.</p>
              ) : (
                <div className="list-stack">
                  {assignments.map((a) => (
                    <div key={a.id} className="item-card">
                      <div className="item-top">
                        <strong>{a.title} ({a.subject})</strong>
                        <span className="badge">
                          Due: {new Date(a.due_date).toLocaleDateString("en-IN")} • {a.max_marks} Marks
                        </span>
                      </div>
                      <p className="muted-text">{a.description}</p>
                      {a.file_name && (
                        <a
                          className="small-btn"
                          style={{ marginTop: "8px" }}
                          href={`${API_BASE}/api/assignments/${a.id}/download`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <Download size={13} /> Download Attachment ({a.file_name})
                        </a>
                      )}

                      {a.my_submission ? (
                        <div className="submission-status-box">
                          <CheckCircle2 size={15} />
                          <span>
                            Status: <strong>{a.my_submission.status}</strong> ({a.my_submission.file_name})
                            {a.my_submission.marks !== null &&
                              ` • Marks: ${a.my_submission.marks}/${a.max_marks}`}
                            {a.my_submission.feedback && ` • Feedback: ${a.my_submission.feedback}`}
                          </span>
                        </div>
                      ) : null}

                      <form
                        className="inline-upload-form"
                        onSubmit={(e) => handleAssignmentSubmit(e, a.id)}
                      >
                        <input
                          type="file"
                          accept=".pdf,.doc,.docx,.zip,.txt"
                          onChange={(e) =>
                            setSubmissionFiles({
                              ...submissionFiles,
                              [a.id]: e.target.files?.[0] || null,
                            })
                          }
                          required
                        />
                        <input
                          placeholder="Optional remarks..."
                          value={submissionRemarks[a.id] || ""}
                          onChange={(e) =>
                            setSubmissionRemarks({
                              ...submissionRemarks,
                              [a.id]: e.target.value,
                            })
                          }
                        />
                        <button type="submit" className="small-btn accent">
                          <Upload size={13} /> {a.my_submission ? "Re-submit" : "Submit PDF"}
                        </button>
                      </form>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "resume" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><Briefcase size={18} /> AI Placement Resume Matcher</h3>
                <form className="stack-form" onSubmit={handleResumeMatch}>
                  <label className="field-label">Upload Resume (PDF/TXT)</label>
                  <input
                    type="file"
                    accept=".pdf,.txt"
                    onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
                  />
                  <textarea
                    rows="4"
                    placeholder="Or paste your resume text here..."
                    value={resumeText}
                    onChange={(e) => setResumeText(e.target.value)}
                  />
                  <textarea
                    rows="4"
                    placeholder="Paste Target Job Description / Company Requirements (e.g. Python, FastAPI, React, SQL, Machine Learning)..."
                    value={resumeJd}
                    onChange={(e) => setResumeJd(e.target.value)}
                    required
                  />
                  <button type="submit" className="primary-btn" disabled={resumeLoading}>
                    {resumeLoading ? "Analyzing Resume..." : "Check Match % with AI"}
                  </button>
                </form>
              </div>

              <div className="saas-card">
                <h3>Match Analysis</h3>
                {!resumeResult ? (
                  <p className="muted-text">
                    Upload your resume and paste a job description to see your compatibility score and skill gaps.
                  </p>
                ) : (
                  <div className="resume-result">
                    <div className="match-score-circle">
                      <strong>{resumeResult.match_percentage}%</strong>
                      <span>Match Score</span>
                    </div>
                    <p className="muted-text">{resumeResult.summary}</p>
                    <div>
                      <strong className="mini-heading">Matched Skills</strong>
                      <div className="chip-wrap">
                        {resumeResult.matched_skills.map((s) => (
                          <span key={s} className="skill-chip matched">{s}</span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <strong className="mini-heading">Missing / Recommended Skills</strong>
                      <div className="chip-wrap">
                        {resumeResult.missing_skills.map((s) => (
                          <span key={s} className="skill-chip missing">{s}</span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <strong className="mini-heading">Actionable Tips</strong>
                      <ul className="role-feature-list">
                        {resumeResult.recommendations.map((rec, i) => (
                          <li key={i}>{rec}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "complaints" && (
          <div className="page-fade">
            <div className="grid-2">
              <div className="saas-card">
                <h3><User size={18} /> My Student Profile</h3>
                <form className="stack-form" onSubmit={saveStudentProfile}>
                  <input
                    placeholder="Enrollment Number (e.g. 0832AD241001)"
                    value={profileForm.enrollment_number}
                    onChange={(e) => setProfileForm({ ...profileForm, enrollment_number: e.target.value })}
                    required
                  />
                  <select
                    value={profileForm.department_id}
                    onChange={(e) => setProfileForm({ ...profileForm, department_id: e.target.value })}
                  >
                    <option value="">Select Department</option>
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>{d.name} ({d.code})</option>
                    ))}
                  </select>
                  <input
                    type="number"
                    min="1"
                    max="8"
                    placeholder="Semester (1-8)"
                    value={profileForm.semester}
                    onChange={(e) => setProfileForm({ ...profileForm, semester: e.target.value })}
                  />
                  <input
                    placeholder="Phone"
                    value={profileForm.phone}
                    onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                  />
                  <button type="submit" className="primary-btn">Save Profile</button>
                </form>
              </div>

              <div className="saas-card">
                <h3><MessageSquareWarning size={18} /> Raise & Track Complaint</h3>
                <form className="stack-form" onSubmit={submitComplaint}>
                  <select
                    value={complaintForm.category}
                    onChange={(e) => setComplaintForm({ ...complaintForm, category: e.target.value })}
                  >
                    <option value="Hostel">Hostel</option>
                    <option value="Wi-Fi">Wi-Fi / Internet</option>
                    <option value="Bus">Bus / Transport</option>
                    <option value="Classroom">Classroom / Lab</option>
                    <option value="Library">Library</option>
                    <option value="Fees">Fees / Accounts</option>
                    <option value="General">General</option>
                  </select>
                  <input
                    placeholder="Issue Subject"
                    value={complaintForm.subject}
                    onChange={(e) => setComplaintForm({ ...complaintForm, subject: e.target.value })}
                    required
                  />
                  <textarea
                    rows="3"
                    placeholder="Describe your issue (min 10 chars)..."
                    value={complaintForm.description}
                    onChange={(e) => setComplaintForm({ ...complaintForm, description: e.target.value })}
                    required
                  />
                  <button type="submit" className="primary-btn">Submit Grievance Ticket</button>
                </form>

                <div className="list-stack" style={{ marginTop: "14px" }}>
                  {complaints.map((c) => (
                    <div key={c.id} className="item-card">
                      <div className="item-top">
                        <strong>{c.subject}</strong>
                        <div style={{ display: "flex", gap: "6px" }}>
                          <span className="badge">{c.category}</span>
                          <span className={`status-pill status-${c.status.toLowerCase().replace(" ", "-")}`}>
                            {c.status}
                          </span>
                        </div>
                      </div>
                      <p className="muted-text">{c.description}</p>
                      {c.admin_response && <p className="admin-reply">Admin Reply: {c.admin_response}</p>}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
