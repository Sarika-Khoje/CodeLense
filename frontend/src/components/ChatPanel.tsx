import { useEffect, useRef } from "react";
import { Menu, SendHorizontal } from "lucide-react";
import type { ChatMessage, Source } from "../types";
import { MarkdownMessage } from "./MarkdownMessage";

function SourceCitation({ source }: { source: Source }) {
  const label = source.function_name
    ? `function ${source.function_name}`
    : source.class_name
    ? `class ${source.class_name}`
    : null;

  return (
    <div className="flex items-start gap-2 border-l-2 border-cite bg-cite-bg px-3 py-1.5 text-xs dark:border-cite-dark dark:bg-cite-bg-dark">
      <span className="mt-0.5 font-mono text-cite dark:text-cite-dark">▸</span>
      <div className="font-mono text-ink dark:text-ink-dark">
        <span className="font-medium">{source.file_path}</span>
        <span className="text-muted dark:text-muted-dark">
          :{source.start_line}-{source.end_line}
        </span>
        {label && <span className="ml-2 text-muted dark:text-muted-dark">{label}</span>}
      </div>
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1 px-1 py-2" aria-label="CodeLense is thinking">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted dark:bg-muted-dark"
          style={{ animationDelay: `${i * 120}ms` }}
        />
      ))}
    </div>
  );
}

interface ChatPanelProps {
  messages: ChatMessage[];
  isAsking: boolean;
  projectReady: boolean;
  isDark: boolean;
  onAsk: (question: string) => void;
  onOpenSidebar: () => void;
}

export function ChatPanel({
  messages,
  isAsking,
  projectReady,
  isDark,
  onAsk,
  onOpenSidebar,
}: ChatPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isAsking]);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const value = inputRef.current?.value.trim();
    if (!value || !projectReady || isAsking) return;
    onAsk(value);
    if (inputRef.current) inputRef.current.value = "";
  }

  return (
    <div className="flex h-full flex-1 flex-col">
      <header className="flex items-center gap-3 border-b border-border px-4 py-3 dark:border-border-dark md:hidden">
        <button
          type="button"
          onClick={onOpenSidebar}
          className="text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
          aria-label="Open sidebar"
        >
          <Menu size={20} />
        </button>
        <span className="font-mono text-sm font-semibold text-ink dark:text-ink-dark">CodeLense</span>
      </header>

      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto px-4 py-6 sm:px-8">
        {messages.length === 0 && (
          <div className="flex h-full items-center justify-center text-center">
            <p className="max-w-sm text-sm text-muted dark:text-muted-dark">
              {projectReady
                ? 'Project indexed. Ask something about how it works — e.g. "how does the login flow work?"'
                : "Upload a zipped project to get started."}
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            id={msg.id}
            className={msg.role === "user" ? "flex justify-end" : "flex justify-start"}
          >
            <div
              className={
                msg.role === "user"
                  ? "max-w-[80%] rounded-lg bg-action px-4 py-2.5 text-sm text-white"
                  : "max-w-[85%] space-y-2"
              }
            >
              {msg.role === "user" ? (
                msg.text
              ) : (
                <div
                  className={
                    "rounded-lg border px-4 py-3 text-sm " +
                    (msg.isError
                      ? "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300"
                      : "border-border bg-panel text-ink dark:border-border-dark dark:bg-panel-dark dark:text-ink-dark")
                  }
                >
                  <MarkdownMessage text={msg.text} isDark={isDark} />
                </div>
              )}

              {msg.sources && msg.sources.length > 0 && (
                <div className="space-y-1">
                  <p className="px-1 text-[11px] font-medium uppercase tracking-wide text-muted dark:text-muted-dark">
                    Sources
                  </p>
                  {msg.sources.map((s, i) => (
                    <SourceCitation key={i} source={s} />
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {isAsking && <TypingIndicator />}
      </div>

      <form onSubmit={handleSubmit} className="border-t border-border px-4 py-4 dark:border-border-dark sm:px-8">
        <div className="flex items-center gap-2">
          <input
            ref={inputRef}
            type="text"
            placeholder={projectReady ? "Ask about this codebase…" : "Upload a project first"}
            disabled={!projectReady || isAsking}
            className="flex-1 rounded-md border border-border bg-panel px-3 py-2.5 text-sm text-ink placeholder:text-muted disabled:opacity-60 dark:border-border-dark dark:bg-panel-dark dark:text-ink-dark dark:placeholder:text-muted-dark"
          />
          <button
            type="submit"
            disabled={!projectReady || isAsking}
            className="flex items-center gap-1.5 rounded-md bg-action px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-action-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            <SendHorizontal size={15} />
            Ask
          </button>
        </div>
      </form>
    </div>
  );
}
