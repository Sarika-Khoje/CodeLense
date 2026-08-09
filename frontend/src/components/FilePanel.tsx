import { useEffect, useState } from "react";
import { SyntaxHighlighter } from "../syntaxHighlighter";
import { oneDark, oneLight } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Check, Copy, FlaskConical, ShieldAlert, Sparkles, X } from "lucide-react";
import {
  analyzeFile,
  explainFile,
  generateUnitTest,
  getFileContent,
  listFunctions,
} from "../api";
import type {
  AnalyzeResponse,
  ExplainResponse,
  FileContentResponse,
  FunctionInfo,
  Issue,
  TestGenResponse,
} from "../types";

interface FilePanelProps {
  projectId: string;
  filePath: string;
  isDark: boolean;
  onClose: () => void;
}

type ContentState =
  | { status: "loading" }
  | { status: "ready"; data: FileContentResponse }
  | { status: "error"; message: string };

type ExplainState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: ExplainResponse }
  | { status: "error"; message: string };

type AnalyzeState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: AnalyzeResponse }
  | { status: "error"; message: string };

type FunctionsState =
  | { status: "loading" }
  | { status: "ready"; data: FunctionInfo[] }
  | { status: "error"; message: string };

type TestGenState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: TestGenResponse }
  | { status: "error"; message: string };

const SEVERITY_STYLES: Record<Issue["severity"], string> = {
  high: "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300",
  medium: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
  low: "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300",
};

function IssueCard({ issue }: { issue: Issue }) {
  return (
    <div className="rounded-md border border-border px-3 py-2 dark:border-border-dark">
      <div className="mb-1 flex items-center gap-2">
        <span
          className={
            "rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide " +
            SEVERITY_STYLES[issue.severity]
          }
        >
          {issue.severity}
        </span>
        <p className="text-sm font-medium text-ink dark:text-ink-dark">{issue.title}</p>
        {issue.line !== null && (
          <span className="ml-auto font-mono text-[11px] text-muted dark:text-muted-dark">
            line {issue.line}
          </span>
        )}
      </div>
      <p className="text-xs text-muted dark:text-muted-dark">{issue.description}</p>
    </div>
  );
}

function TestCodeBlock({ data, isDark }: { data: TestGenResponse; isDark: boolean }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(data.test_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  // Strip a leading/trailing markdown fence if the model included one
  // despite the system prompt asking for code only.
  const code = data.test_code
    .trim()
    .replace(/^```[a-zA-Z]*\n/, "")
    .replace(/```$/, "")
    .trim();

  return (
    <div className="overflow-hidden rounded-md border border-border dark:border-border-dark">
      <div className="flex items-center justify-between border-b border-border bg-paper px-2.5 py-1 dark:border-border-dark dark:bg-paper-dark">
        <span className="font-mono text-[11px] text-muted dark:text-muted-dark">
          test for {data.function_name}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-muted transition-colors hover:bg-border hover:text-ink dark:text-muted-dark dark:hover:bg-border-dark dark:hover:text-ink-dark"
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <SyntaxHighlighter
        language={data.language}
        style={isDark ? oneDark : oneLight}
        customStyle={{ margin: 0, fontSize: "0.78rem", padding: "0.75rem" }}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
}

export function FilePanel({ projectId, filePath, isDark, onClose }: FilePanelProps) {
  const [content, setContent] = useState<ContentState>({ status: "loading" });
  const [explain, setExplain] = useState<ExplainState>({ status: "idle" });
  const [analyze, setAnalyze] = useState<AnalyzeState>({ status: "idle" });
  const [functions, setFunctions] = useState<FunctionsState>({ status: "loading" });
  const [selectedFn, setSelectedFn] = useState<FunctionInfo | null>(null);
  const [testGen, setTestGen] = useState<TestGenState>({ status: "idle" });

  useEffect(() => {
    setContent({ status: "loading" });
    setExplain({ status: "idle" });
    setAnalyze({ status: "idle" });
    setFunctions({ status: "loading" });
    setSelectedFn(null);
    setTestGen({ status: "idle" });

    getFileContent(projectId, filePath)
      .then((data) => setContent({ status: "ready", data }))
      .catch((err) =>
        setContent({ status: "error", message: err instanceof Error ? err.message : "Failed to load file." })
      );

    listFunctions(projectId, filePath)
      .then((data) => {
        setFunctions({ status: "ready", data });
        setSelectedFn(data.find((f) => f.kind !== "class") ?? data[0] ?? null);
      })
      .catch((err) =>
        setFunctions({
          status: "error",
          message: err instanceof Error ? err.message : "Failed to list functions.",
        })
      );
  }, [projectId, filePath]);

  async function handleExplain() {
    setExplain({ status: "loading" });
    try {
      const data = await explainFile(projectId, filePath);
      setExplain({ status: "ready", data });
    } catch (err) {
      setExplain({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to generate explanation.",
      });
    }
  }

  async function handleAnalyze() {
    setAnalyze({ status: "loading" });
    try {
      const data = await analyzeFile(projectId, filePath);
      setAnalyze({ status: "ready", data });
    } catch (err) {
      setAnalyze({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to scan file.",
      });
    }
  }

  async function handleGenerateTest() {
    if (!selectedFn) return;
    setTestGen({ status: "loading" });
    try {
      const data = await generateUnitTest(
        projectId,
        filePath,
        selectedFn.start_line,
        selectedFn.end_line
      );
      setTestGen({ status: "ready", data });
    } catch (err) {
      setTestGen({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to generate test.",
      });
    }
  }

  return (
    <aside className="fixed inset-y-0 right-0 z-30 flex w-full flex-col border-l border-border bg-panel dark:border-border-dark dark:bg-panel-dark sm:w-[440px] lg:static lg:w-[420px]">
      <div className="flex items-center justify-between border-b border-border px-4 py-3 dark:border-border-dark">
        <p className="truncate font-mono text-sm font-medium text-ink dark:text-ink-dark" title={filePath}>
          {filePath}
        </p>
        <button
          type="button"
          onClick={onClose}
          className="shrink-0 text-muted hover:text-ink dark:text-muted-dark dark:hover:text-ink-dark"
          aria-label="Close file panel"
        >
          <X size={18} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto">
        {content.status === "loading" && (
          <p className="p-4 text-sm text-muted dark:text-muted-dark">Loading file…</p>
        )}
        {content.status === "error" && (
          <p className="p-4 text-sm text-red-600 dark:text-red-400">{content.message}</p>
        )}
        {content.status === "ready" && (
          <>
            {/* File metadata */}
            <div className="flex gap-4 border-b border-border px-4 py-2.5 text-xs text-muted dark:border-border-dark dark:text-muted-dark">
              <span>{content.data.language}</span>
              <span>{content.data.line_count} lines</span>
              {explain.status === "ready" && <span>{explain.data.chunk_count} indexed chunks</span>}
            </div>

            {/* Action buttons */}
            <div className="flex flex-wrap gap-2 border-b border-border px-4 py-3 dark:border-border-dark">
              {explain.status === "idle" && (
                <button
                  type="button"
                  onClick={handleExplain}
                  className="flex items-center gap-1.5 rounded-md bg-action px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-action-hover"
                >
                  <Sparkles size={13} />
                  Explain this file
                </button>
              )}
              {analyze.status === "idle" && (
                <button
                  type="button"
                  onClick={handleAnalyze}
                  className="flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-paper dark:border-border-dark dark:text-ink-dark dark:hover:bg-paper-dark"
                >
                  <ShieldAlert size={13} />
                  Scan for issues
                </button>
              )}
            </div>

            {/* AI explanation */}
            {explain.status !== "idle" && (
              <div className="border-b border-border px-4 py-3 dark:border-border-dark">
                {explain.status === "loading" && (
                  <p className="text-xs text-muted dark:text-muted-dark">Generating explanation…</p>
                )}
                {explain.status === "error" && (
                  <p className="text-xs text-red-600 dark:text-red-400">{explain.message}</p>
                )}
                {explain.status === "ready" && (
                  <div>
                    <p className="mb-1 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-muted dark:text-muted-dark">
                      <Sparkles size={12} />
                      AI explanation
                    </p>
                    <p className="whitespace-pre-wrap text-sm text-ink dark:text-ink-dark">
                      {explain.data.explanation}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Bug/security scan results */}
            {analyze.status !== "idle" && (
              <div className="space-y-2 border-b border-border px-4 py-3 dark:border-border-dark">
                <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-muted dark:text-muted-dark">
                  <ShieldAlert size={12} />
                  Issues found
                </p>
                {analyze.status === "loading" && (
                  <p className="text-xs text-muted dark:text-muted-dark">Scanning for issues…</p>
                )}
                {analyze.status === "error" && (
                  <p className="text-xs text-red-600 dark:text-red-400">{analyze.message}</p>
                )}
                {analyze.status === "ready" && analyze.data.issues.length === 0 && (
                  <p className="text-xs text-muted dark:text-muted-dark">
                    No issues found in this file.
                  </p>
                )}
                {analyze.status === "ready" &&
                  analyze.data.issues.map((issue, i) => <IssueCard key={i} issue={issue} />)}
              </div>
            )}

            {/* Unit test generation */}
            {functions.status === "ready" && functions.data.length > 0 && (
              <div className="space-y-2 border-b border-border px-4 py-3 dark:border-border-dark">
                <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-muted dark:text-muted-dark">
                  <FlaskConical size={12} />
                  Generate unit test
                </p>
                <div className="flex gap-2">
                  <select
                    value={selectedFn ? `${selectedFn.start_line}-${selectedFn.end_line}` : ""}
                    onChange={(e) => {
                      const found = functions.data.find(
                        (f) => `${f.start_line}-${f.end_line}` === e.target.value
                      );
                      setSelectedFn(found ?? null);
                      setTestGen({ status: "idle" });
                    }}
                    className="flex-1 rounded-md border border-border bg-panel px-2 py-1.5 font-mono text-xs text-ink dark:border-border-dark dark:bg-panel-dark dark:text-ink-dark"
                  >
                    {functions.data.map((f) => (
                      <option key={`${f.start_line}-${f.end_line}`} value={`${f.start_line}-${f.end_line}`}>
                        {f.kind === "class" ? "class " : f.kind === "method" ? "  · " : "fn "}
                        {f.name}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={handleGenerateTest}
                    disabled={!selectedFn || testGen.status === "loading"}
                    className="shrink-0 rounded-md bg-action px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-action-hover disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    Generate
                  </button>
                </div>

                {testGen.status === "loading" && (
                  <p className="text-xs text-muted dark:text-muted-dark">Writing a test…</p>
                )}
                {testGen.status === "error" && (
                  <p className="text-xs text-red-600 dark:text-red-400">{testGen.message}</p>
                )}
                {testGen.status === "ready" && <TestCodeBlock data={testGen.data} isDark={isDark} />}
              </div>
            )}

            {/* Syntax highlighted code */}
            <SyntaxHighlighter
              language={content.data.language}
              style={isDark ? oneDark : oneLight}
              showLineNumbers
              customStyle={{ margin: 0, fontSize: "0.78rem", padding: "0.75rem" }}
            >
              {content.data.content}
            </SyntaxHighlighter>
          </>
        )}
      </div>
    </aside>
  );
}
