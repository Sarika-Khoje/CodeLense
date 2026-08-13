import { X } from "lucide-react";
import type { EndpointInfo } from "../types";

export type EndpointsState =
  | { status: "loading" }
  | { status: "ready"; endpoints: EndpointInfo[] }
  | { status: "error"; message: string };

interface EndpointsPanelProps {
  state: EndpointsState;
  onClose: () => void;
  onOpenFile: (path: string) => void;
}

const METHOD_STYLES: Record<string, string> = {
  GET: "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
  POST: "bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300",
  PUT: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
  PATCH: "bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300",
  DELETE: "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300",
};

function EndpointRow({ ep, onOpenFile }: { ep: EndpointInfo; onOpenFile: (path: string) => void }) {
  return (
    <div className="border-b border-border px-4 py-2.5 last:border-b-0 dark:border-border-dark">
      <div className="flex items-center gap-2">
        <span
          className={
            "rounded px-1.5 py-0.5 text-[10px] font-semibold " +
            (METHOD_STYLES[ep.method] ?? "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300")
          }
        >
          {ep.method}
        </span>
        <span className="truncate font-mono text-sm text-ink dark:text-ink-dark">{ep.path}</span>
      </div>
      {ep.description && (
        <p className="mt-0.5 text-xs text-muted dark:text-muted-dark">{ep.description}</p>
      )}
      <button
        type="button"
        onClick={() => onOpenFile(ep.file_path)}
        className="mt-0.5 font-mono text-[11px] text-action hover:underline dark:text-action"
      >
        {ep.file_path}:{ep.line}
        {ep.handler && <span className="text-muted dark:text-muted-dark"> — {ep.handler}</span>}
      </button>
    </div>
  );
}

export function EndpointsPanel({ state, onClose, onOpenFile }: EndpointsPanelProps) {
  return (
    <aside className="fixed inset-y-0 right-0 z-30 flex w-full flex-col border-l border-border bg-panel dark:border-border-dark dark:bg-panel-dark sm:w-[440px] lg:static lg:w-[420px]">
      <div className="flex items-center justify-between border-b border-border px-4 py-3 dark:border-border-dark">
        <p className="font-mono text-sm font-medium text-ink dark:text-ink-dark">API Endpoints</p>
        <button
          type="button"
          onClick={onClose}
          className="text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
          aria-label="Close endpoints panel"
        >
          <X size={18} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto">
        {state.status === "loading" && (
          <p className="p-4 text-sm text-muted dark:text-muted-dark">Scanning source for routes…</p>
        )}
        {state.status === "error" && (
          <p className="p-4 text-sm text-red-600 dark:text-red-400">{state.message}</p>
        )}
        {state.status === "ready" && state.endpoints.length === 0 && (
          <p className="p-4 text-sm text-muted dark:text-muted-dark">
            No API routes found (looked for FastAPI/Flask-style decorators and Express-style
            route calls).
          </p>
        )}
        {state.status === "ready" &&
          state.endpoints.map((ep, i) => <EndpointRow key={i} ep={ep} onOpenFile={onOpenFile} />)}
      </div>
    </aside>
  );
}
