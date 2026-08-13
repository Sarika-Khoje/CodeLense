import { useRef, useState } from "react";
import {
  FileCode,
  GitBranch,
  History,
  Moon,
  Network,
  Route,
  Settings,
  Sparkles,
  Sun,
  Upload,
  X,
} from "lucide-react";
import type { FileInfo } from "../types";

export type UploadState =
  | { status: "idle" }
  | { status: "uploading"; fileName: string }
  | { status: "ready"; fileName: string; chunksIndexed: number }
  | { status: "error"; message: string };

interface QuestionHistoryItem {
  id: string;
  text: string;
}

interface SidebarProps {
  uploadState: UploadState;
  onFileUpload: (file: File) => void;
  onGithubImport: (repoUrl: string) => void;
  files: FileInfo[];
  selectedFilePath: string | null;
  onSelectFile: (path: string) => void;
  questionHistory: QuestionHistoryItem[];
  onJumpToQuestion: (id: string) => void;
  isDark: boolean;
  onToggleDark: () => void;
  isOpen: boolean;
  onClose: () => void;
  projectReady: boolean;
  onGenerateReadme: () => void;
  isGeneratingReadme: boolean;
  onShowEndpoints: () => void;
  isLoadingEndpoints: boolean;
  onShowArchitecture: () => void;
  isLoadingArchitecture: boolean;
}

function SectionHeading({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <div className="flex items-center gap-1.5 px-3 pb-1.5 pt-4 text-[11px] font-semibold uppercase tracking-wide text-muted dark:text-muted-dark">
      {icon}
      {label}
    </div>
  );
}

export function Sidebar({
  uploadState,
  onFileUpload,
  onGithubImport,
  files,
  selectedFilePath,
  onSelectFile,
  questionHistory,
  onJumpToQuestion,
  isDark,
  onToggleDark,
  isOpen,
  onClose,
  projectReady,
  onGenerateReadme,
  isGeneratingReadme,
  onShowEndpoints,
  isLoadingEndpoints,
  onShowArchitecture,
  isLoadingArchitecture,
}: SidebarProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [githubUrl, setGithubUrl] = useState("");

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) onFileUpload(file);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleGithubSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = githubUrl.trim();
    if (!trimmed || uploadState.status === "uploading") return;
    onGithubImport(trimmed);
    setGithubUrl("");
  }

  return (
    <>
      {/* Mobile overlay backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/30 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={
          "fixed inset-y-0 left-0 z-30 flex w-72 flex-col border-r border-border bg-panel transition-transform dark:border-border-dark dark:bg-panel-dark md:static md:translate-x-0 " +
          (isOpen ? "translate-x-0" : "-translate-x-full")
        }
      >
        <div className="flex items-center justify-between border-b border-border px-4 py-4 dark:border-border-dark">
          <h1 className="font-mono text-lg font-semibold tracking-tight text-ink dark:text-ink-dark">
            CodeLense
          </h1>
          <button
            type="button"
            onClick={onClose}
            className="text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark md:hidden"
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto">
          {/* Upload */}
          <div className="px-3 pt-4">
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-md bg-action px-3 py-2.5 text-sm font-medium text-white transition-colors hover:bg-action-hover">
              <Upload size={15} />
              {uploadState.status === "uploading" ? "Uploading…" : "Upload project (.zip)"}
              <input
                ref={fileInputRef}
                type="file"
                accept=".zip"
                className="hidden"
                onChange={handleFileChange}
                disabled={uploadState.status === "uploading"}
              />
            </label>
            {uploadState.status === "ready" && (
              <p className="mt-1.5 px-1 text-xs text-muted dark:text-muted-dark">
                <span className="font-mono">{uploadState.fileName}</span> —{" "}
                {uploadState.chunksIndexed} chunks indexed
              </p>
            )}
            {uploadState.status === "error" && (
              <p className="mt-1.5 px-1 text-xs text-red-600 dark:text-red-400">
                {uploadState.message}
              </p>
            )}

            <div className="my-3 flex items-center gap-2">
              <div className="h-px flex-1 bg-border dark:bg-border-dark" />
              <span className="text-[11px] text-muted dark:text-muted-dark">or</span>
              <div className="h-px flex-1 bg-border dark:bg-border-dark" />
            </div>

            <form onSubmit={handleGithubSubmit} className="flex items-center gap-1.5">
              <div className="flex flex-1 items-center gap-1.5 rounded-md border border-border px-2 py-1.5 dark:border-border-dark">
                <GitBranch size={13} className="shrink-0 text-muted dark:text-muted-dark" />
                <input
                  type="text"
                  value={githubUrl}
                  onChange={(e) => setGithubUrl(e.target.value)}
                  placeholder="github.com/owner/repo"
                  disabled={uploadState.status === "uploading"}
                  className="w-full min-w-0 bg-transparent text-xs text-ink placeholder:text-muted disabled:opacity-60 dark:text-ink-dark dark:placeholder:text-muted-dark"
                />
              </div>
              <button
                type="submit"
                disabled={!githubUrl.trim() || uploadState.status === "uploading"}
                className="shrink-0 rounded-md bg-action px-2.5 py-1.5 text-xs font-medium text-white transition-colors hover:bg-action-hover disabled:cursor-not-allowed disabled:opacity-50"
              >
                Import
              </button>
            </form>
          </div>

          {/* Project files */}
          <SectionHeading icon={<FileCode size={13} />} label="Project files" />
          {files.length === 0 ? (
            <p className="px-3 pb-2 text-xs text-muted dark:text-muted-dark">
              No project uploaded yet.
            </p>
          ) : (
            <ul className="pb-2">
              {files.map((f) => (
                <li key={f.path}>
                  <button
                    type="button"
                    onClick={() => onSelectFile(f.path)}
                    className={
                      "block w-full truncate px-3 py-1 text-left font-mono text-xs transition-colors " +
                      (f.path === selectedFilePath
                        ? "bg-action/10 text-action dark:bg-action/20 dark:text-action"
                        : "text-ink hover:bg-paper dark:text-ink-dark dark:hover:bg-paper-dark")
                    }
                    title={f.path}
                  >
                    {f.path}
                  </button>
                </li>
              ))}
            </ul>
          )}

          {/* Tools */}
          <SectionHeading icon={<Sparkles size={13} />} label="Tools" />
          <div className="space-y-2 px-3 pb-2">
            <button
              type="button"
              onClick={onGenerateReadme}
              disabled={!projectReady || isGeneratingReadme}
              className="flex w-full items-center justify-center gap-1.5 rounded-md border border-border px-3 py-2 text-xs font-medium text-ink transition-colors hover:bg-paper disabled:cursor-not-allowed disabled:opacity-50 dark:border-border-dark dark:text-ink-dark dark:hover:bg-paper-dark"
            >
              <Sparkles size={13} />
              {isGeneratingReadme ? "Generating…" : "Generate README"}
            </button>
            <button
              type="button"
              onClick={onShowEndpoints}
              disabled={!projectReady || isLoadingEndpoints}
              className="flex w-full items-center justify-center gap-1.5 rounded-md border border-border px-3 py-2 text-xs font-medium text-ink transition-colors hover:bg-paper disabled:cursor-not-allowed disabled:opacity-50 dark:border-border-dark dark:text-ink-dark dark:hover:bg-paper-dark"
            >
              <Route size={13} />
              {isLoadingEndpoints ? "Scanning…" : "Extract API endpoints"}
            </button>
            <button
              type="button"
              onClick={onShowArchitecture}
              disabled={!projectReady || isLoadingArchitecture}
              className="flex w-full items-center justify-center gap-1.5 rounded-md border border-border px-3 py-2 text-xs font-medium text-ink transition-colors hover:bg-paper disabled:cursor-not-allowed disabled:opacity-50 dark:border-border-dark dark:text-ink-dark dark:hover:bg-paper-dark"
            >
              <Network size={13} />
              {isLoadingArchitecture ? "Analyzing…" : "Explain architecture"}
            </button>
          </div>

          {/* Chat history */}
          <SectionHeading icon={<History size={13} />} label="Chat history" />
          {questionHistory.length === 0 ? (
            <p className="px-3 pb-2 text-xs text-muted dark:text-muted-dark">
              Questions you ask will show up here.
            </p>
          ) : (
            <ul className="pb-2">
              {questionHistory.map((q) => (
                <li key={q.id}>
                  <button
                    type="button"
                    onClick={() => onJumpToQuestion(q.id)}
                    className="block w-full truncate px-3 py-1 text-left text-xs text-ink hover:bg-paper dark:text-ink-dark dark:hover:bg-paper-dark"
                    title={q.text}
                  >
                    {q.text}
                  </button>
                </li>
              ))}
            </ul>
          )}

          {/* Settings */}
          <SectionHeading icon={<Settings size={13} />} label="Settings" />
          <div className="px-3 pb-4">
            <button
              type="button"
              onClick={onToggleDark}
              className="flex w-full items-center justify-between rounded-md border border-border px-3 py-2 text-xs text-ink transition-colors hover:bg-paper dark:border-border-dark dark:text-ink-dark dark:hover:bg-paper-dark"
            >
              <span>Dark mode</span>
              {isDark ? <Moon size={14} /> : <Sun size={14} />}
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
