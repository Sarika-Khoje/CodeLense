# CodeLense — Frontend

Full dashboard UI: sidebar (upload, project file tree, chat history,
dark-mode toggle), a center chat panel, and a right file panel. React +
TypeScript + Tailwind, built with Vite.

## Setup

Make sure the backend is running first (see `../README.md`):
```bash
# in one terminal, from the backend/ folder
uvicorn main:app --reload --port 8000
```

Then, in another terminal:
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**.

If your backend runs somewhere other than `http://localhost:8000`, change
`API_BASE` in `src/api.ts`.

## What's here

```
src/
  App.tsx                    # layout composition + all top-level state
  api.ts, types.ts             # typed fetch client, mirrors backend Pydantic models
  hooks/useDarkMode.ts           # dark mode toggle (Tailwind class strategy + localStorage)
  syntaxHighlighter.ts             # shared PrismLight instance, only registers the
                                     # languages CodeLense actually needs (keeps the
                                     # bundle small vs. importing all of Prism)
  components/
    Sidebar.tsx      # upload/GitHub-import controls, project file list, chat history, tools, settings
    ChatPanel.tsx      # message thread, input, citation strips, typing indicator
    FilePanel.tsx        # selected file: metadata, syntax-highlighted code, "Explain
                           # this file", issue scan, unit test generation
    ReadmePanel.tsx         # generated README (copy/download)
    EndpointsPanel.tsx        # extracted API routes
    ArchitecturePanel.tsx      # architecture explanation
    MarkdownMessage.tsx          # renders assistant answers as markdown; fenced code
                                   # blocks get real syntax highlighting + a copy button
```

## Design notes

**Citations vs. code blocks — two different visual languages, on purpose.**
Retrieval citations (`SourceCitation` in `ChatPanel.tsx`) render as a plain,
amber left-rule strip — they're metadata about where an answer came from,
not something you'd copy. Code the model writes inline (in `MarkdownMessage`)
gets full syntax highlighting and a copy button, because that *is* something
you'd copy. Using the same visual treatment for both would blur "this is a
citation" and "this is a code sample" together.

**Three-panel layout, not tabs.** Sidebar (navigation), chat (the primary
task), and file panel (contextual detail) stay visually distinct rather than
living behind a tab switcher, so asking a question and inspecting the file
it cited about can happen side by side instead of losing your place.

**Dark mode uses Tailwind's `class` strategy with an explicit dark-token
palette** (`*-dark` colors in `tailwind.config.js`), not just CSS filters or
`prefers-color-scheme` alone — the toggle in Settings can override the OS
preference, and every component references both variants explicitly via
`dark:` classes, so nothing is left inconsistently themed.

**Chat history in the sidebar is client-side only.** It's a list of this
session's questions (from React state), letting you jump back to any earlier
answer in the transcript — not a persisted multi-session history, since the
backend doesn't store past conversations (see the "Known limitations"
section in the root README).
