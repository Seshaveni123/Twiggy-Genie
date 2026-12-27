import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Bot, MessageSquarePlus, Mic, MicOff, Send, Sparkles, Trash2, User, Volume2, VolumeX, Wrench } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { ConversationSummary, ToolTraceItem } from '../types';

const ACTIVE_CONV_KEY = 'twiggy_genie_active_conversation';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  tool_calls?: ToolTraceItem[];
}

export function GenieChatPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeId, setActiveId] = useState<string | null>(
    searchParams.get('c') || sessionStorage.getItem(ACTIVE_CONV_KEY),
  );
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [listening, setListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState('');
  const [speechLang, setSpeechLang] = useState<'en-IN' | 'hi-IN'>('en-IN');
  const [ttsEnabled, setTtsEnabled] = useState(false);
  const recognitionRef = useRef<any>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const selectSeqRef = useRef(0);

  const speakText = (text: string) => {
    if (!ttsEnabled || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = speechLang;
    window.speechSynthesis.speak(utter);
  };

  const handleVoiceInput = () => {
    // Toggle off if already recording
    if (recognitionRef.current && listening) {
      recognitionRef.current.stop();
      return;
    }
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      setError('Speech recognition is not supported in this browser. Try Chrome or Edge.');
      return;
    }
    setError('');
    setInterimTranscript('');

    const recognition = new SR();
    recognitionRef.current = recognition;
    recognition.lang = speechLang;
    recognition.continuous = false;
    recognition.interimResults = true;

    const baseInput = input.trim();
    let finalSegments = '';

    recognition.onstart = () => {
      setListening(true);
      setInterimTranscript('');
    };
    recognition.onend = () => {
      setListening(false);
      setInterimTranscript('');
      recognitionRef.current = null;
    };
    recognition.onerror = (e: any) => {
      setListening(false);
      setInterimTranscript('');
      recognitionRef.current = null;
      setError(`Microphone error: ${e.error || 'permission denied'}`);
    };
    recognition.onresult = (event: any) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        const text = (res?.[0]?.transcript || '').trim();
        if (!text) continue;
        if (res.isFinal) {
          finalSegments = finalSegments ? `${finalSegments} ${text}` : text;
        } else {
          interim = interim ? `${interim} ${text}` : text;
        }
      }
      setInterimTranscript(interim);
      if (finalSegments) {
        setInput(baseInput ? `${baseInput} ${finalSegments}` : finalSegments);
      }
    };
    recognition.start();
  };

  const welcomeMessage: Message = {
    role: 'assistant',
    content: `Hi ${user?.name?.split(' ')[0] || 'there'}! I'm Twiggy Genie. I'll respect your ${user?.diet} diet${
      user?.allergens?.length ? ` and exclude ${user.allergens.join(', ')}` : ''
    }. What are you craving today?`,
  };

  const loadConversations = async () => {
    try {
      const list = await api.listConversations();
      setConversations(list);
      return list;
    } catch {
      return [];
    }
  };

  const selectConversation = async (id: string) => {
    const seq = ++selectSeqRef.current;
    setActiveId(id);
    sessionStorage.setItem(ACTIVE_CONV_KEY, id);
    setSearchParams({ c: id }, { replace: true });
    setError('');
    try {
      const detail = await api.getConversation(id);
      if (seq !== selectSeqRef.current) return; // ignore stale response
      setMessages(
        detail.messages.length > 0
          ? detail.messages.map((m) => ({ role: m.role, content: m.content, tool_calls: m.tool_calls }))
          : [welcomeMessage],
      );
    } catch {
      if (seq !== selectSeqRef.current) return;
      setActiveId(null);
      sessionStorage.setItem(ACTIVE_CONV_KEY, 'NEW');
      setMessages([welcomeMessage]);
    }
  };

  useEffect(() => {
    void (async () => {
      const list = await loadConversations();
      const stored = searchParams.get('c') || sessionStorage.getItem(ACTIVE_CONV_KEY);
      if (stored === 'NEW') {
        setActiveId(null);
        setMessages([welcomeMessage]);
        return;
      }
      const target = stored || list[0]?.id;
      if (target) {
        await selectConversation(target);
      } else {
        setMessages([welcomeMessage]);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const handleNewChat = () => {
    selectSeqRef.current += 1; // cancel any pending selectConversation response
    setActiveId(null);
    sessionStorage.setItem(ACTIVE_CONV_KEY, 'NEW');
    setSearchParams({}, { replace: true });
    setMessages([welcomeMessage]);
    setInput('');
    setInterimTranscript('');
    setError('');
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteConversation(id);
      const list = await loadConversations();
      if (activeId === id) {
        if (list[0]) await selectConversation(list[0].id);
        else handleNewChat();
      }
    } catch (err: any) {
      setError(err.message || 'Could not delete conversation');
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || sending) return;

    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    setInput('');
    setSending(true);
    setError('');

    try {
      const res = await api.chatWithGenie(text, activeId, history);
      setActiveId(res.conversation_id);
      sessionStorage.setItem(ACTIVE_CONV_KEY, res.conversation_id);
      setSearchParams({ c: res.conversation_id }, { replace: true });
      setMessages((prev) => [...prev, { role: 'assistant', content: res.reply, tool_calls: res.tool_calls }]);
      speakText(res.reply);
      await loadConversations();
    } catch (err: any) {
      setError(err.message || 'Failed to reach Genie AI.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-4.5rem)] max-w-7xl gap-4 px-4 py-4">
      {/* Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col rounded-3xl border border-orange-100 bg-white p-3 shadow-sm md:flex">
        <button
          onClick={handleNewChat}
          className="mb-3 flex w-full items-center justify-center gap-2 rounded-2xl bg-orange-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-600"
        >
          <MessageSquarePlus className="h-4 w-4" /> New Chat
        </button>
        <div className="flex-1 space-y-1 overflow-y-auto">
          {conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => void selectConversation(c.id)}
              className={`group flex cursor-pointer items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs transition ${
                activeId === c.id ? 'bg-orange-50 font-semibold text-orange-700' : 'text-slate-600 hover:bg-slate-50'
              }`}
            >
              <span className="truncate">{c.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void handleDelete(c.id);
                }}
                className="opacity-0 transition hover:text-red-600 group-hover:opacity-100"
                title="Delete chat"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          {conversations.length === 0 && (
            <p className="px-2 py-4 text-center text-xs text-slate-400">No saved chats yet.</p>
          )}
        </div>
      </aside>

      {/* Main chat */}
      <div className="flex flex-1 flex-col">
        <div className="mb-3 flex items-center justify-between rounded-2xl border border-orange-200 bg-orange-50 px-5 py-3">
          <div className="flex items-center gap-2.5">
            <Sparkles className="h-5 w-5 text-orange-600" />
            <div>
              <h1 className="text-sm font-bold text-slate-900">Twiggy Genie AI Assistant</h1>
              <p className="text-xs text-slate-600">
                Diet: <span className="font-semibold capitalize">{user?.diet}</span> · City: {user?.city} · Budget: ₹{user?.default_budget}
              </p>
            </div>
          </div>
          <button
            onClick={handleNewChat}
            className="rounded-xl border border-orange-200 bg-white px-3 py-1.5 text-xs font-semibold text-orange-600 md:hidden"
          >
            New Chat
          </button>
        </div>

        {error && <div className="mb-3 rounded-xl bg-red-50 px-4 py-2.5 text-sm text-red-700">{error}</div>}

        <div className="flex-1 space-y-4 overflow-y-auto rounded-3xl border border-orange-100 bg-white p-5 shadow-sm">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-orange-100 text-orange-600">
                  <Bot className="h-4 w-4" />
                </div>
              )}
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm ${
                  m.role === 'user'
                    ? 'bg-orange-500 text-white'
                    : 'border border-slate-200 bg-slate-50 text-slate-800'
                }`}
              >
                <p className="whitespace-pre-wrap">{m.content}</p>
                {m.tool_calls && m.tool_calls.length > 0 && (
                  <div className="mt-3 space-y-1.5 border-t border-slate-200 pt-2">
                    {m.tool_calls.map((tc, i) => (
                      <div key={i} className="flex items-center gap-1.5 text-xs text-slate-500">
                        <Wrench className="h-3 w-3 text-orange-500" />
                        <span className="font-mono font-semibold">{tc.tool}</span>
                        {'error' in tc.result && (
                          <span className="text-red-600">({String(tc.result.error)})</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
              {m.role === 'user' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                  <User className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}
          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Sparkles className="h-4 w-4 animate-pulse text-orange-500" /> Genie is thinking...
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {interimTranscript && (
          <div className="mt-2 rounded-xl bg-orange-50 px-3 py-1.5 text-xs italic text-orange-700">
            Listening: {interimTranscript}
          </div>
        )}
        <form onSubmit={handleSend} className="mt-3 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setSpeechLang((l) => (l === 'en-IN' ? 'hi-IN' : 'en-IN'))}
            title="Switch voice language (English / Hinglish)"
            className="rounded-2xl border border-orange-200 bg-white px-3 py-3 text-xs font-semibold text-orange-600 hover:bg-orange-50"
          >
            {speechLang === 'en-IN' ? 'EN' : 'HI/EN'}
          </button>
          <button
            type="button"
            onClick={handleVoiceInput}
            title="Voice input (English / Hinglish)"
            className={`inline-flex items-center justify-center rounded-2xl border px-3.5 py-3 transition ${
              listening
                ? 'border-red-500 bg-red-50 text-red-600 animate-pulse'
                : 'border-slate-300 bg-white text-slate-600 hover:border-orange-400 hover:text-orange-600'
            }`}
          >
            {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => {
              if (ttsEnabled && 'speechSynthesis' in window) window.speechSynthesis.cancel();
              setTtsEnabled((v) => !v);
            }}
            title={ttsEnabled ? 'Mute voice replies' : 'Unmute voice replies'}
            className={`inline-flex items-center justify-center rounded-2xl border px-3.5 py-3 transition ${
              ttsEnabled
                ? 'border-orange-400 bg-orange-50 text-orange-600'
                : 'border-slate-300 bg-white text-slate-500 hover:text-orange-600'
            }`}
          >
            {ttsEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder='Speak or type: "Mujhe kuch spicy chicken order karna hai"'
            className="min-w-[200px] flex-1 rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-100"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-2xl bg-orange-500 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-orange-600 disabled:opacity-60"
          >
            <Send className="h-4 w-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
}
