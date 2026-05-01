import { Conversation, ConversationDetail } from '../types';

const API_BASE = 'http://127.0.0.1:8000/api';
const TOKEN = 'dev-token';

function authHeaders(): HeadersInit {
  return {
    'Authorization': `Bearer ${TOKEN}`,
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };
}

// ─── Conversations ────────────────────────────────────────────────────────────

export async function fetchConversations(): Promise<Conversation[]> {
  const res = await fetch(`${API_BASE}/conversations`, { headers: authHeaders() });
  if (!res.ok) throw new Error('Failed to fetch conversations');
  return res.json();
}

export async function createConversation(title: string): Promise<Conversation> {
  const res = await fetch(`${API_BASE}/conversations`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ title }),
  });
  if (!res.ok) {
    const msg = await res.text().catch(() => 'Unknown error');
    throw new Error(`${res.status} - ${msg}`);
  }
  return res.json();
}

export async function fetchConversation(id: number): Promise<ConversationDetail> {
  const res = await fetch(`${API_BASE}/conversations/${id}`, { headers: authHeaders() });
  if (!res.ok) throw new Error('Failed to fetch conversation');
  return res.json();
}

export async function renameConversation(id: number, title: string): Promise<Conversation> {
  const res = await fetch(`${API_BASE}/conversations/${id}`, {
    method: 'PATCH',
    headers: authHeaders(),
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error('Failed to rename conversation');
  return res.json();
}

export async function deleteConversation(id: number): Promise<void> {
  const res = await fetch(`${API_BASE}/conversations/${id}`, {
    method: 'DELETE',
    headers: {
      'Authorization': `Bearer ${TOKEN}`,
      'Accept': 'application/json',
    },
  });
  if (!res.ok) {
    const msg = await res.text().catch(() => 'Unknown error');
    throw new Error(`${res.status} - ${msg}`);
  }
}

// ─── Chat Streaming ───────────────────────────────────────────────────────────

export async function streamChat(
  conversationId: number,
  content: string,
  onToken: (token: string) => void,
  onDone: (conversationId: number) => void,
  onError: (error: string) => void,
): Promise<void> {
  let res: Response;

  try {
    res = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ conversation_id: conversationId, message: content }),
    });
  } catch {
    onError('Cannot reach the server. Is the backend running?');
    return;
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
    onError(err.detail || `Request failed (${res.status})`);
    return;
  }

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const data = line.slice(6).trim();
      try {
        const parsed = JSON.parse(data);
        if (parsed.type === 'token' && parsed.content) {
          onToken(parsed.content);
        } else if (parsed.type === 'done') {
          onDone(parsed.conversation_id ?? conversationId);
        } else if (parsed.type === 'error') {
          onError(parsed.message ?? 'Stream error');
        }
      } catch {
        // ignore malformed lines
      }
    }
  }
}
