import { useEffect, useState } from "react";
import {
  Bot,
  Clock,
  FileText,
  History,
  Plus,
  Send,
  Trash2,
  User,
} from "lucide-react";
import { apiFetch } from "../api";

const QUICK_PROMPTS = [
  "What is machine learning?",
  "What deadlines are coming up for me?",
  "What is the semester fee and late fee rule?",
  "Explain NLP preprocessing pipeline from notes",
  "What is my attendance and how many bunks do I have?",
  "What scholarships are available at my campus?",
];

export default function ChatbotPage({ user, showToast }) {
  const [question, setQuestion] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatSessions, setChatSessions] = useState([]);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: `Hello${user ? `, ${user.full_name}` : ""}! I'm CampusMindAI. Ask me general questions or about campus resources, deadlines, notes, attendance, and your timetable.`,
      sources: [],
      intent: "general",
    },
  ]);

  useEffect(() => {
    if (user) loadSessions();
  }, [user]);

  const loadSessions = async () => {
    try {
      const sessions = await apiFetch("/api/chat/sessions");
      setChatSessions(sessions);
    } catch {
      setChatSessions([]);
    }
  };

  const openChatSession = async (sid) => {
    try {
      const data = await apiFetch(`/api/chat/sessions/${sid}`);
      setSessionId(data.session_id);
      setMessages(
        data.messages.map((m) => ({
          role: m.role,
          text: m.content,
          intent: m.intent,
          sources: m.sources || [],
        }))
      );
    } catch (err) {
      showToast(err.message);
    }
  };

  const deleteSession = async (e, sid) => {
    e.stopPropagation();
    try {
      await apiFetch(`/api/chat/sessions/${sid}`, { method: "DELETE" });
      if (sessionId === sid) startNewChat();
      loadSessions();
      showToast("Chat session deleted");
    } catch (err) {
      showToast(err.message);
    }
  };

  const startNewChat = () => {
    setSessionId(null);
    setMessages([
      {
        role: "assistant",
        text: "Started a new conversation. Ask me about any topic or about campus resources, deadlines, attendance, and notes.",
        sources: [],
        intent: "general",
      },
    ]);
  };

  const sendMessage = async (e, customText = null) => {
    if (e) e.preventDefault();
    const userQuestion = (customText ?? question).trim();
    if (!userQuestion || chatLoading) return;

    setMessages((prev) => [...prev, { role: "user", text: userQuestion }]);
    if (!customText) setQuestion("");
    setChatLoading(true);

    try {
      const data = await apiFetch("/api/chat", {
        method: "POST",
        body: JSON.stringify({ question: userQuestion, session_id: sessionId }),
      });
      if (data.session_id) setSessionId(data.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data.answer,
          sources: data.sources || [],
          intent: data.intent || "general",
        },
      ]);
      if (user) loadSessions();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: err.message || "Couldn't reach the backend server.",
          sources: [],
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <section className="section-container page-fade">
      <div className="page-title-bar">
        <div>
          <span className="section-tag">GENERAL + CAMPUS AI ASSISTANT</span>
          <h1>CampusMindAI Assistant</h1>
          <p className="muted-text">
            Ask general questions or get source-grounded help with campus resources, uploaded notes, deadlines, and your personal records.
          </p>
        </div>
        <button className="new-chat-button" onClick={startNewChat}>
          <Plus size={16} /> New Chat
        </button>
      </div>

      <div className="chat-workspace-grid">
        {/* Session History Sidebar */}
        <aside className="chat-sidebar saas-card">
          <div className="chat-sidebar-head">
            <History size={16} />
            <strong>Chat History</strong>
          </div>
          {!user ? (
            <p className="muted-xs">
              Sign in to save & revisit your multi-turn conversations and get personalized deadline/attendance answers.
            </p>
          ) : chatSessions.length === 0 ? (
            <p className="muted-xs">No saved conversations yet. Ask a question to start!</p>
          ) : (
            <div className="session-list">
              {chatSessions.map((s) => (
                <div
                  key={s.session_id}
                  className={`session-item ${sessionId === s.session_id ? "active" : ""}`}
                  onClick={() => openChatSession(s.session_id)}
                >
                  <div className="session-title">{s.title}</div>
                  <div className="session-meta">
                    <span>{s.message_count} msgs</span>
                    <button
                      className="icon-btn"
                      title="Delete session"
                      onClick={(e) => deleteSession(e, s.session_id)}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </aside>

        {/* Main Chat Panel */}
        <div className="chat-panel-3d">
          <div className="chat-header">
            <div className="chat-title">
              <div className="bot-icon"><Bot size={22} /></div>
              <div>
                <h2>Smart Campus Assistant</h2>
                <span>
                <span className="online-dot"></span> General answers • Cited campus sources
                </span>
              </div>
            </div>
          </div>

          <div className="quick-prompts">
            {QUICK_PROMPTS.map((qp) => (
              <button key={qp} className="prompt-chip" onClick={() => sendMessage(null, qp)}>
                {qp}
              </button>
            ))}
          </div>

          <div className="chat-messages tall">
            {messages.map((message, index) => (
              <div className={`message ${message.role}`} key={index}>
                <div className="message-avatar">
                  {message.role === "assistant" ? <Bot size={18} /> : <User size={18} />}
                </div>
                <div className="message-content">
                  <span>
                    {message.role === "assistant" ? "CampusMindAI" : "You"}
                    {message.intent && message.role === "assistant" && (
                      <em className="intent-tag">{message.intent}</em>
                    )}
                  </span>
                  <p>{message.text}</p>
                  {message.sources && message.sources.length > 0 && (
                    <div className="source-pills">
                      {message.sources.slice(0, 4).map((src, i) => (
                        <span key={i} className="source-pill cited">
                          <FileText size={11} />{" "}
                          {src.file_name && src.page_number
                            ? `${src.file_name} • Page ${src.page_number}`
                            : `${src.source_type.toUpperCase()}: ${src.question.slice(0, 42)}`}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {chatLoading && (
              <div className="loading-message">
                <Clock size={16} /> Thinking and gathering relevant information...
              </div>
            )}
          </div>

          <form className="chat-input-area" onSubmit={sendMessage}>
            <input
              type="text"
              placeholder="Ask any question, or ask about campus information..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit" disabled={chatLoading || !question.trim()}>
              <Send size={18} />
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}
