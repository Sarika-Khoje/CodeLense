import { useState } from "react";
import { Check, Copy, X } from "lucide-react";
import { MarkdownMessage } from "./MarkdownMessage";

export type ArchitectureState =
  | { status: "loading" }
  | { status: "ready"; explanation: string }
  | { status: "error"; message: string };

interface ArchitecturePanelProps {
  state: ArchitectureState;
  isDark: boolean;
  onClose: () => void;
  onRetry: () => void;
}

export function ArchitecturePanel({ state, isDark, onClose, onRetry }: ArchitecturePanelProps) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    if (state.status !== "ready") return;
    await navigator.clipboard.writeText(state.explanation);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <aside className="fixed inset-y-0 right-0 z-30 flex w-full flex-col border-l border-border bg-panel dark:border-border-dark dark:bg-panel-dark sm:w-[440px] lg:static lg:w-[420px]">
      <div className="flex items-center justify-between border-b border-border px-4 py-3 dark:border-border-dark">
        <p className="font-mono text-sm font-medium text-ink dark:text-ink-dark">Architecture</p>
        <div className="flex items-center gap-3">
          {state.status === "ready" && (
            <button
              type="button"
              onClick={handleCopy}
              className="flex items-center gap-1 text-xs text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
              aria-label={copied ? "Copied" : "Copy explanation"}
            >
              {copied ? <Check size={14} /> : <Copy size={14} />}
              {copied ? "Copied" : "Copy"}
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            className="text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
            aria-label="Close architecture panel"
          >
            <X size={18} />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-4">
        {state.status === "loading" && (
          <p className="text-sm text-muted dark:text-muted-dark">
            Reading the project structure and import graph…
          </p>
        )}
        {state.status === "error" && (
          <div className="space-y-2">
            <p className="text-sm text-red-600 dark:text-red-400">{state.message}</p>
            <button
              type="button"
              onClick={onRetry}
              className="rounded-md bg-action px-3 py-1.5 text-xs font-medium text-white hover:bg-action-hover"
            >
              Try again
            </button>
          </div>
        )}
        {state.status === "ready" && (
          <MarkdownMessage text={state.explanation} isDark={isDark} />
        )}
      </div>
    </aside>
  );
}
