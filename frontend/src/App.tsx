import { useState, useEffect, useRef } from 'react';
import { Conversation, Message } from './types';
import {
  fetchConversations,
  createConversation,
  fetchConversation,
  deleteConversation,
  renameConversation,
  streamChat,
} from './services/api';
import NeuralBackground from './components/NeuralBackground';
import MessageContent from './components/MessageContent';
import './App.css';

// Derive a readable conversation title from the user's first message,
// the same way ChatGPT/Claude.ai do — trim to 50 chars at a word boundary.
function generateTitle(message: string): string {
  const MAX = 50;
  const trimmed = message.trim().replace(/\s+/g, ' ');
  if (trimmed.length <= MAX) return trimmed;
  const cut = trimmed.slice(0, MAX);
  const lastSpace = cut.lastIndexOf(' ');
  return (lastSpace > 20 ? cut.slice(0, lastSpace) : cut) + '…';
}

export default function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const activeIdRef = useRef<number | null>(null);

  // Keep ref in sync with state so async callbacks always read the latest value
  useEffect(() => {
    activeIdRef.current = activeId;
  }, [activeId]);

  // Load conversations on mount
  useEffect(() => {
    loadConversations();
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingText]);

  // Auto-resize textarea
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
  }, [input]);

  async function loadConversations() {
    try {
      const data = await fetchConversations();
      setConversations(data);
    } catch {
      setError('Could not load conversations. Is the backend running?');
    }
  }

  async function handleSelectConversation(id: number) {
    if (isStreaming) return;
    try {
      setActiveId(id);
      setStreamingText('');
      setError(null);
      const data = await fetchConversation(id);
      setMessages(data.messages ?? []);
    } catch {
      setError('Failed to load messages');
    }
  }

  async function handleNewConversation() {
    try {
      const conv = await createConversation('New Conversation');
      setConversations(prev => [conv, ...prev]);
      setActiveId(conv.id);
      setMessages([]);
      setStreamingText('');
      setError(null);
    } catch (err) {
      setError(`Create failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  }

  async function handleDelete(id: number, e: React.MouseEvent) {
    e.stopPropagation();
    e.preventDefault();
    try {
      await deleteConversation(id);
    } catch (err) {
      setError(`Delete failed: ${err instanceof Error ? err.message : 'Unknown error'}`);
      return;
    }
    setConversations(prev => prev.filter(c => c.id !== id));
    if (activeIdRef.current === id) {
      setActiveId(null);
      setMessages([]);
    }
  }

  async function handleSend() {
    if (!input.trim() || !activeId || isStreaming) return;

    const userContent = input.trim();
    setInput('');
    setError(null);

    // Snapshot whether this is the very first message in the conversation
    // so we can auto-generate a title once the AI replies (like ChatGPT).
    const isFirstMessage = messages.length === 0;

    // Add user message to UI immediately
    const tempUserMsg: Message = {
      id: Date.now(),
      conversation_id: activeId,
      role: 'user',
      content: userContent,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMsg]);
    setIsStreaming(true);
    setStreamingText('');

    let fullResponse = '';

    await streamChat(
      activeId,
      userContent,
      (token) => {
        fullResponse += token;
        setStreamingText(fullResponse);
      },
      (convId) => {
        // Add AI message to local state — survives until user switches away
        const aiMsg: Message = {
          id: Date.now() + 1,
          conversation_id: convId,
          role: 'assistant',
          content: fullResponse,
          created_at: new Date().toISOString(),
        };
        setMessages(prev => [...prev, aiMsg]);
        setStreamingText('');
        setIsStreaming(false);

        if (isFirstMessage) {
          // Auto-title the conversation from the first user message
          const newTitle = generateTitle(userContent);
          renameConversation(convId, newTitle)
            .then(() => {
              // Update sidebar instantly without a full reload
              setConversations(prev =>
                prev.map(c => c.id === convId ? { ...c, title: newTitle } : c)
              );
            })
            .catch(() => {
              // Title rename failed — just refresh sidebar as normal
              loadConversations();
            });
        } else {
          // Refresh sidebar timestamps for subsequent messages
          loadConversations();
        }
      },
      (err) => {
        setError(err);
        setIsStreaming(false);
        setStreamingText('');
      },
    );
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  const activeTitle = conversations.find(c => c.id === activeId)?.title ?? 'Conversation';

  return (
    <div className="app">

      {/* ── GLOBAL ERROR BANNER ───────────────────────────────── */}
      {error && (
        <div className="global-error">
          {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      <div className="app-body">
      {/* ── SIDEBAR ───────────────────────────────────────────── */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-top">
          <div className="sidebar-header">
            <span className="logo">🔒</span>
            {sidebarOpen && <span className="logo-text">Secure AI Chat</span>}
          </div>
          <button className="toggle-btn" onClick={() => setSidebarOpen(p => !p)} title="Toggle sidebar">
            {sidebarOpen ? '◀' : '▶'}
          </button>
        </div>

        <button className="new-chat-btn" onClick={handleNewConversation} title="New Chat">
          <span className="plus">+</span>
          {sidebarOpen && <span>New Chat</span>}
        </button>

        {sidebarOpen && (
          <nav className="conversation-list">
            {conversations.length === 0 ? (
              <p className="no-convs">No conversations yet</p>
            ) : (
              conversations.map(conv => (
                <div
                  key={conv.id}
                  className={`conv-item ${conv.id === activeId ? 'active' : ''}`}
                  onClick={() => handleSelectConversation(conv.id)}
                >
                  <span className="conv-icon">💬</span>
                  <span className="conv-title">{conv.title}</span>
                  <button
                    className="del-btn"
                    onClick={(e) => handleDelete(conv.id, e)}
                    title="Delete"
                  >
                    ×
                  </button>
                </div>
              ))
            )}
          </nav>
        )}

        {sidebarOpen && (
          <div className="sidebar-footer">
            <span className="dev-badge">🔧 Dev Mode</span>
          </div>
        )}
      </aside>

      {/* ── MAIN AREA ─────────────────────────────────────────── */}
      <main className="main">
        {/* Animated neural network — always rendered behind all chat content */}
        <NeuralBackground />

        {!activeId ? (

          /* Welcome Screen */
          <div className="welcome">
            <div className="welcome-card">
              <div className="welcome-icon">🔒</div>
              <h1>Secure AI Chat</h1>
              <p>Your company's private AI assistant.<br />All conversations are stored securely.</p>
              <button className="welcome-btn" onClick={handleNewConversation}>
                Start a New Conversation
              </button>
            </div>
          </div>

        ) : (
          <>
            {/* Chat Header */}
            <header className="chat-header">
              <h3>{activeTitle}</h3>
              <span className="model-badge">GPT-4o</span>
            </header>

            {/* Messages */}
            <div className="messages">
              {messages.length === 0 && !isStreaming && (
                <div className="empty-hint">
                  <p>👋 Send a message to start chatting</p>
                </div>
              )}

              {messages.map(msg => (
                <div key={msg.id} className={`msg ${msg.role}`}>
                  <div className="msg-avatar">
                    {msg.role === 'user' ? '👤' : '🤖'}
                  </div>
                  <div className="msg-bubble">
                    <MessageContent content={msg.content} isUser={msg.role === 'user'} />
                  </div>
                </div>
              ))}

              {/* Live streaming response */}
              {isStreaming && (
                <div className="msg assistant streaming">
                  <div className="msg-avatar">🤖</div>
                  <div className="msg-bubble">
                    <MessageContent content={streamingText || ' '} />
                    <span className="cursor">▋</span>
                  </div>
                </div>
              )}

              {error && (
                <div className="error-bar">
                  ⚠️ {error}
                  <button onClick={() => setError(null)}>×</button>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="input-area">
              <div className={`input-box ${isStreaming ? 'disabled' : ''}`}>
                <textarea
                  ref={textareaRef}
                  className="input-field"
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Type a message… (Enter to send, Shift+Enter for new line)"
                  disabled={isStreaming}
                  rows={1}
                />
                <button
                  className="send-btn"
                  onClick={handleSend}
                  disabled={!input.trim() || isStreaming}
                  title="Send"
                >
                  {isStreaming ? (
                    <span className="spinner">⏳</span>
                  ) : (
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                      <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
                    </svg>
                  )}
                </button>
              </div>
              <p className="input-hint">
                Secured by FastAPI • Rate limited • Prompt injection protected
              </p>
            </div>
          </>
        )}
      </main>
      </div>
    </div>
  );
}
