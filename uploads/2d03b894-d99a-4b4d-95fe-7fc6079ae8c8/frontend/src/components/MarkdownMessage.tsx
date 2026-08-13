import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { SyntaxHighlighter } from "../syntaxHighlighter";
import {
  oneDark,
  oneLight,
} from "react-syntax-highlighter/dist/esm/styles/prism";
import { Check, Copy } from "lucide-react";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <button
      type="button"
      onClick={handleCopy}
      className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-muted transition-colors hover:bg-border hover:text-ink dark:text-muted-dark dark:hover:bg-border-dark dark:hover:text-ink-dark"
      aria-label={copied ? "Copied" : "Copy code"}
    >
      {copied ? <Check size={12} /> : <Copy size={12} />}
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

/** Renders assistant answers as markdown, with fenced code blocks getting
 * real syntax highlighting (matching the app's light/dark theme) plus a
 * copy button -- distinct from the raw-text SourceCitation strips, which
 * are for the retrieval citations, not for code the model wrote inline. */
export function MarkdownMessage({ text, isDark }: { text: string; isDark: boolean }) {
  return (
    <div className="prose prose-sm max-w-none prose-p:my-1.5 prose-headings:my-2 dark:prose-invert">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code(props) {
            const { className, children, ...rest } = props;
            const match = /language-(\w+)/.exec(className || "");
            const codeText = String(children).replace(/\n$/, "");

            if (!match) {
              // inline code, e.g. `functionName`
              return (
                <code
                  className="rounded bg-cite-bg px-1 py-0.5 font-mono text-[0.85em] text-cite dark:bg-cite-bg-dark dark:text-cite-dark"
                  {...rest}
                >
                  {children}
                </code>
              );
            }

            return (
              <div className="my-2 overflow-hidden rounded-md border border-border dark:border-border-dark">
                <div className="flex items-center justify-between border-b border-border bg-paper px-2.5 py-1 dark:border-border-dark dark:bg-paper-dark">
                  <span className="font-mono text-[11px] text-muted dark:text-muted-dark">
                    {match[1]}
                  </span>
                  <CopyButton text={codeText} />
                </div>
                <SyntaxHighlighter
                  language={match[1]}
                  style={isDark ? oneDark : oneLight}
                  customStyle={{ margin: 0, fontSize: "0.8rem", padding: "0.75rem" }}
                >
                  {codeText}
                </SyntaxHighlighter>
              </div>
            );
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
