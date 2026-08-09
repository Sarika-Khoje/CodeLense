import { useState } from "react";
import { Check, Copy, Download, X } from "lucide-react";
import { MarkdownMessage } from "./MarkdownMessage";

export type ReadmeState =
  | { status: "loading" }
  | { status: "ready"; markdown: string }
  | { status: "error"; message: string };

interface ReadmePanelProps {
  state: ReadmeState;
  isDark: boolean;
  onClose: () => void;
  onRegenerate: () => void;
}

export function ReadmePanel({ state, isDark, onClose, onRegenerate }: ReadmePanelProps) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    if (state.status !== "ready") return;
    await navigator.clipboard.writeText(state.markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  function handleDownload() {
    if (state.status !== "ready") return;
    const blob = new Blob([state.markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "README.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <aside className="fixed inset-y-0 right-0 z-30 flex w-full flex-col border-l border-border bg-panel dark:border-border-dark dark:bg-panel-dark sm:w-[440px] lg:static lg:w-[420px]">
      <div className="flex items-center justify-between border-b border-border px-4 py-3 dark:border-border-dark">
        <p className="font-mono text-sm font-medium text-ink dark:text-ink-dark">
          Generated README.md
        </p>
        <div className="flex items-center gap-3">
          {state.status === "ready" && (
            <>
              <button
                type="button"
                onClick={handleCopy}
                className="flex items-center gap-1 text-xs text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
                aria-label={copied ? "Copied" : "Copy README"}
              >
                {copied ? <Check size={14} /> : <Copy size={14} />}
                {copied ? "Copied" : "Copy"}
              </button>
              <button
                type="button"
                onClick={handleDownload}
                className="flex items-center gap-1 text-xs text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
                aria-label="Download README.md"
              >
                <Download size={14} />
                Download
              </button>
            </>
          )}
          <button
            type="button"
            onClick={onClose}
            className="text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
            aria-label="Close README panel"
          >
            <X size={18} />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-4">
        {state.status === "loading" && (
          <p className="text-sm text-muted dark:text-muted-dark">
            Reading the project structure and drafting a README…
          </p>
        )}
        {state.status === "error" && (
          <div className="space-y-2">
            <p className="text-sm text-red-600 dark:text-red-400">{state.message}</p>
            <button
              type="button"
              onClick={onRegenerate}
              className="rounded-md bg-action px-3 py-1.5 text-xs font-medium text-white hover:bg-action-hover"
            >
              Try again
            </button>
          </div>
        )}
        {state.status === "ready" && (
          <MarkdownMessage text={state.markdown} isDark={isDark} />
        )}
      </div>
    </aside>
  );
}
