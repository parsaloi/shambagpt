import { useEffect, useMemo, useRef, useState } from "react";

const DEFAULT_ENDPOINT = "/chat";  // proxied to http://localhost:8000/chat via vite.config.js
const STORAGE_KEY = "shambagpt.chatEndpoint";
const DEMO_MODE_KEY = "shambagpt.demoMode";
const STARTER_MESSAGE =
  "Habari! I am ShambaGPT. Ask me about maize diseases, planting, pests, fertilizer, or field management.";

function GearIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M19.4 13.5c.1-.5.1-1 .1-1.5s0-1-.1-1.5l2-1.5-2-3.5-2.4 1a7.8 7.8 0 0 0-2.6-1.5L14 2.5h-4l-.4 2.5A7.8 7.8 0 0 0 7 6.5l-2.4-1-2 3.5 2 1.5c-.1.5-.1 1-.1 1.5s0 1 .1 1.5l-2 1.5 2 3.5 2.4-1a7.8 7.8 0 0 0 2.6 1.5l.4 2.5h4l.4-2.5a7.8 7.8 0 0 0 2.6-1.5l2.4 1 2-3.5-2-1.5ZM12 15.5A3.5 3.5 0 1 1 12 8a3.5 3.5 0 0 1 0 7.5Z" />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 4h14v2H5V4Zm1 4h12l-1 12H7L6 8Zm4 2v8h2v-8h-2Zm4 0v8h2v-8h-2Z" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 20.5 21 12 3 3.5v6.6l11 1.9-11 1.9v6.6Z" />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m6.4 5 12.6 12.6-1.4 1.4L5 6.4 6.4 5Zm12.6 1.4L6.4 19 5 17.6 17.6 5 19 6.4Z" />
    </svg>
  );
}

function BrandMark() {
  return (
    <div className="brand-mark" aria-hidden="true">
      <span />
    </div>
  );
}

function Header({ connectionLabel, onClear, onOpenSettings }) {
  return (
    <header className="chat-header">
      <div className="brand-lockup">
        <BrandMark />
        <div>
          <h1>ShambaGPT</h1>
          <p>{connectionLabel}</p>
        </div>
      </div>

      <div className="header-actions">
        <button
          className="icon-button"
          type="button"
          aria-label="Connection settings"
          title="Connection settings"
          onClick={onOpenSettings}
        >
          <GearIcon />
        </button>
        <button
          className="icon-button"
          type="button"
          aria-label="New chat"
          title="New chat"
          onClick={onClear}
        >
          <TrashIcon />
        </button>
      </div>
    </header>
  );
}

function TypingDots() {
  return (
    <span className="typing-dots" aria-label="ShambaGPT is thinking">
      <span />
      <span />
      <span />
    </span>
  );
}

function Message({ message }) {
  const isUser = message.role === "user";
  const paragraphs = String(message.content || "")
    .split(/\n{2,}/)
    .map((part) => part.trim())
    .filter(Boolean);

  return (
    <article className={`message ${isUser ? "user-message" : "bot-message"}`}>
      <div className="avatar" aria-hidden="true">
        {isUser ? "Y" : "S"}
      </div>
      <div
        className={[
          "bubble",
          message.status ? "status-bubble" : "",
          message.error ? "error-text" : "",
        ]
          .filter(Boolean)
          .join(" ")}
      >
        {message.typing ? (
          <TypingDots />
        ) : paragraphs.length ? (
          paragraphs.map((paragraph, index) => <p key={index}>{paragraph}</p>)
        ) : (
          <p>I did not receive a response.</p>
        )}
      </div>
    </article>
  );
}

function MessageList({ messages }) {
  const listRef = useRef(null);

  useEffect(() => {
    listRef.current?.scrollTo({
      top: listRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  return (
    <div className="messages" ref={listRef} aria-live="polite">
      {messages.map((message) => (
        <Message key={message.id} message={message} />
      ))}
    </div>
  );
}

function Composer({ disabled, value, onChange, onSubmit }) {
  const textareaRef = useRef(null);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) {
      return;
    }

    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 150)}px`;
  }, [value]);

  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSubmit(event);
    }
  }

  return (
    <form className="composer" onSubmit={onSubmit}>
      <textarea
        ref={textareaRef}
        rows="1"
        value={value}
        disabled={disabled}
        placeholder="Uliza ShambaGPT kuhusu shamba lako..."
        aria-label="Message ShambaGPT"
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
      />
      <button
        className="send-button"
        type="submit"
        disabled={disabled || !value.trim()}
        aria-label="Send message"
        title="Send message"
      >
        <SendIcon />
      </button>
    </form>
  );
}

function SettingsDialog({
  endpoint,
  isOpen,
  onClose,
  onEnableDemo,
  onSaveEndpoint,
}) {
  const dialogRef = useRef(null);
  const [draftEndpoint, setDraftEndpoint] = useState(endpoint);

  useEffect(() => {
    setDraftEndpoint(endpoint);
  }, [endpoint, isOpen]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }

    if (isOpen && !dialog.open) {
      dialog.showModal();
    }

    if (!isOpen && dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  function handleSubmit(event) {
    event.preventDefault();
    onSaveEndpoint(draftEndpoint.trim() || DEFAULT_ENDPOINT);
  }

  return (
    <dialog className="settings-dialog" ref={dialogRef} onClose={onClose}>
      <form className="settings-card" onSubmit={handleSubmit}>
        <header>
          <h2>Connection</h2>
          <button
            className="icon-button"
            type="button"
            aria-label="Close"
            title="Close"
            onClick={onClose}
          >
            <CloseIcon />
          </button>
        </header>

        <label htmlFor="endpointInput">Chat API endpoint</label>
        <input
          id="endpointInput"
          type="url"
          value={draftEndpoint}
          placeholder={DEFAULT_ENDPOINT}
          onChange={(event) => setDraftEndpoint(event.target.value)}
        />

        <div className="settings-actions">
          <button className="secondary-button" type="button" onClick={onEnableDemo}>
            Demo mode
          </button>
          <button className="primary-button" type="submit">
            Save
          </button>
        </div>
      </form>
    </dialog>
  );
}

function createMessage(role, content, extras = {}) {
  return {
    id: crypto.randomUUID(),
    role,
    content,
    ...extras,
  };
}

function parseBotResponse(payload) {
  if (typeof payload === "string") {
    return payload;
  }

  return (
    payload?.reply ||
    payload?.response ||
    payload?.answer ||
    payload?.output ||
    payload?.message ||
    payload?.content ||
    ""
  );
}

function askDemoBot(message) {
  const normalized = message.toLowerCase();

  if (normalized.includes("necrosis") || normalized.includes("mlnd") || normalized.includes("disease") || normalized.includes("ugonjwa")) {
    return "Dalili za MLND ni majani ya njano, kudumaa kwa mmea, na kifo cha mapema. Ng'oa mimea iliyoathirika sana, dhibiti wadudu wanaoeneza virusi, na epuka kusogeza vifaa vya mimea kati ya mashamba. (Source: 5691.pdf)";
  }

  if (normalized.includes("plant") || normalized.includes("panda") || normalized.includes("soil") || normalized.includes("udongo")) {
    return "Mahindi hukua vizuri kwenye udongo wa tifutifu wenye pH 5.5–7.0. Panda mbegu kwa nafasi ya sm 75 kati ya mistari na sm 25–30 kati ya mimea. Tumia mbolea ya DAP wakati wa kupanda. (Source: Maize-MANUAL.pdf)";
  }

  if (normalized.includes("pest") || normalized.includes("viwavi") || normalized.includes("insect") || normalized.includes("wadudu")) {
    return "Fall Armyworm (viwavi wa majani) wanaweza kupoteza mavuno hadi 100%. Angalia mashimo kwenye majani na kinyesi chekundu ndani ya mmea. Tumia dawa kama Emamectin Benzoate au Spinetoram mapema asubuhi. (Source: Global_crop_impacts-1-2.pdf)";
  }

  return "Karibu ShambaGPT! Ninaweza kukusaidia kuhusu dalili za magonjwa ya mahindi, upandaji, wadudu, mbolea, na usimamizi wa shamba. Niambie tatizo lako na nitafuta jibu kutoka kwa nyaraka za KALRO.";
}

export default function App() {
  const [endpoint, setEndpoint] = useState(
    () => localStorage.getItem(STORAGE_KEY) || DEFAULT_ENDPOINT,
  );
  const [demoMode, setDemoMode] = useState(
    () => localStorage.getItem(DEMO_MODE_KEY) === "true",
  );
  const [messages, setMessages] = useState(() => [
    createMessage("assistant", STARTER_MESSAGE),
  ]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  // session_id returned by the backend — keeps conversation history across turns
  const sessionIdRef = useRef(null);

  const connectionLabel = useMemo(
    () => (demoMode ? "Demo mode" : `Connected to ${endpoint}`),
    [demoMode, endpoint],
  );

  const history = useMemo(
    () =>
      messages
        .filter((message) => !message.typing && !message.status)
        .map((message) => ({
          role: message.role,
          content: message.content,
        })),
    [messages],
  );

  async function askBackend(message) {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message,
        // send session_id on follow-up turns so the backend preserves history
        ...(sessionIdRef.current ? { session_id: sessionIdRef.current } : {}),
      }),
    });

    if (!response.ok) {
      throw new Error(`Backend returned HTTP ${response.status}`);
    }

    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      const payload = await response.json();
      // store session_id for all subsequent messages in this conversation
      if (payload?.session_id) {
        sessionIdRef.current = payload.session_id;
      }
      return parseBotResponse(payload);
    }

    return response.text();
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const message = input.trim();
    if (!message || isSending) {
      return;
    }

    const userMessage = createMessage("user", message);
    const typingMessage = createMessage("assistant", "", {
      typing: true,
      status: true,
    });

    setInput("");
    setIsSending(true);
    setMessages((current) => [...current, userMessage, typingMessage]);

    try {
      const reply = demoMode ? askDemoBot(message) : await askBackend(message);
      setMessages((current) =>
        current
          .filter((item) => item.id !== typingMessage.id)
          .concat(createMessage("assistant", reply)),
      );
    } catch (error) {
      console.error(error);
      setMessages((current) =>
        current
          .filter((item) => item.id !== typingMessage.id)
          .concat(
            createMessage(
              "assistant",
              "ShambaGPT could not reach the backend. Open connection settings, confirm the API endpoint, or switch to demo mode.",
              { error: true },
            ),
          ),
      );
    } finally {
      setIsSending(false);
    }
  }

  function handleClear() {
    // tell the backend to discard the current session's history
    if (sessionIdRef.current) {
      const clearUrl = endpoint.replace(/\/chat\/?$/, "/sessions/") + sessionIdRef.current;
      fetch(clearUrl, { method: "DELETE" }).catch(() => {});
      sessionIdRef.current = null;
    }
    setMessages([createMessage("assistant", STARTER_MESSAGE)]);
  }

  function handleSaveEndpoint(nextEndpoint) {
    setEndpoint(nextEndpoint);
    setDemoMode(false);
    localStorage.setItem(STORAGE_KEY, nextEndpoint);
    localStorage.setItem(DEMO_MODE_KEY, "false");
    setSettingsOpen(false);
  }

  function handleEnableDemo() {
    setDemoMode(true);
    localStorage.setItem(DEMO_MODE_KEY, "true");
    setSettingsOpen(false);
  }

  return (
    <main className="app-shell">
      <section className="chat-panel" aria-label="ShambaGPT chat">
        <Header
          connectionLabel={connectionLabel}
          onClear={handleClear}
          onOpenSettings={() => setSettingsOpen(true)}
        />
        <MessageList messages={messages} />
        <Composer
          disabled={isSending}
          value={input}
          onChange={setInput}
          onSubmit={handleSubmit}
        />
      </section>

      <SettingsDialog
        endpoint={endpoint}
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        onEnableDemo={handleEnableDemo}
        onSaveEndpoint={handleSaveEndpoint}
      />
    </main>
  );
}
