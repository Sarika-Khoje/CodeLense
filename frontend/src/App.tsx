import { useMemo, useState } from "react";
import {
  askQuestion,
  generateReadme,
  getArchitectureExplanation,
  getEndpoints,
  listFiles,
  uploadFromGithub,
  uploadProject,
} from "./api";
import { useDarkMode } from "./hooks/useDarkMode";
import { Sidebar, type UploadState } from "./components/Sidebar";
import { ChatPanel } from "./components/ChatPanel";
import { FilePanel } from "./components/FilePanel";
import { ReadmePanel, type ReadmeState } from "./components/ReadmePanel";
import { EndpointsPanel, type EndpointsState } from "./components/EndpointsPanel";
import { ArchitecturePanel, type ArchitectureState } from "./components/ArchitecturePanel";
import type { ChatMessage, FileInfo } from "./types";

export default function App() {
  const [isDark, toggleDark] = useDarkMode();

  const [uploadState, setUploadState] = useState<UploadState>({ status: "idle" });
  const [projectId, setProjectId] = useState<string | null>(null);
  const [files, setFiles] = useState<FileInfo[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isAsking, setIsAsking] = useState(false);
  const [selectedFilePath, setSelectedFilePath] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [readmeState, setReadmeState] = useState<ReadmeState | null>(null);
  const [endpointsState, setEndpointsState] = useState<EndpointsState | null>(null);
  const [architectureState, setArchitectureState] = useState<ArchitectureState | null>(null);

  const projectReady = uploadState.status === "ready" && projectId !== null;

  const questionHistory = useMemo(
    () =>
      messages
        .filter((m): m is ChatMessage & { role: "user" } => m.role === "user")
        .map((m) => ({ id: m.id, text: m.text })),
    [messages]
  );

  // The right panel shows exactly one of: a file, the README, the endpoint
  // list, or the architecture explanation. Every handler that opens one
  // clears the other three.
  function clearRightPanel() {
    setSelectedFilePath(null);
    setReadmeState(null);
    setEndpointsState(null);
    setArchitectureState(null);
  }

  async function handleFileUpload(file: File) {
    setUploadState({ status: "uploading", fileName: file.name });
    setMessages([]);
    setFiles([]);
    clearRightPanel();
    try {
      const result = await uploadProject(file);
      setProjectId(result.project_id);
      setUploadState({
        status: "ready",
        fileName: file.name,
        chunksIndexed: result.chunks_indexed,
      });
      const fileList = await listFiles(result.project_id);
      setFiles(fileList);
    } catch (err) {
      setUploadState({
        status: "error",
        message: err instanceof Error ? err.message : "Upload failed.",
      });
    }
  }

  async function handleGithubImport(repoUrl: string) {
    // Show just "owner/repo" as the label if the URL parses that way,
    // otherwise fall back to the raw input.
    const match = repoUrl.match(/github\.com\/([^/]+\/[^/]+?)(?:\.git)?\/?$/);
    const label = match ? match[1] : repoUrl;

    setUploadState({ status: "uploading", fileName: label });
    setMessages([]);
    setFiles([]);
    clearRightPanel();
    try {
      const result = await uploadFromGithub(repoUrl);
      setProjectId(result.project_id);
      setUploadState({
        status: "ready",
        fileName: label,
        chunksIndexed: result.chunks_indexed,
      });
      const fileList = await listFiles(result.project_id);
      setFiles(fileList);
    } catch (err) {
      setUploadState({
        status: "error",
        message: err instanceof Error ? err.message : "Import failed.",
      });
    }
  }

  async function handleAsk(question: string) {
    if (!projectId) return;
    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", text: question };
    setMessages((prev) => [...prev, userMsg]);
    setIsAsking(true);

    try {
      const res = await askQuestion(projectId, question);
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", text: res.answer, sources: res.sources },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          text: err instanceof Error ? err.message : "Something went wrong.",
          isError: true,
        },
      ]);
    } finally {
      setIsAsking(false);
    }
  }

  function handleSelectFile(path: string) {
    clearRightPanel();
    setSelectedFilePath(path);
    setSidebarOpen(false);
  }

  async function handleGenerateReadme() {
    if (!projectId) return;
    clearRightPanel();
    setReadmeState({ status: "loading" });
    setSidebarOpen(false);
    try {
      const res = await generateReadme(projectId);
      setReadmeState({ status: "ready", markdown: res.readme_markdown });
    } catch (err) {
      setReadmeState({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to generate README.",
      });
    }
  }

  async function handleShowEndpoints() {
    if (!projectId) return;
    clearRightPanel();
    setEndpointsState({ status: "loading" });
    setSidebarOpen(false);
    try {
      const res = await getEndpoints(projectId);
      setEndpointsState({ status: "ready", endpoints: res.endpoints });
    } catch (err) {
      setEndpointsState({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to extract endpoints.",
      });
    }
  }

  async function handleShowArchitecture() {
    if (!projectId) return;
    clearRightPanel();
    setArchitectureState({ status: "loading" });
    setSidebarOpen(false);
    try {
      const res = await getArchitectureExplanation(projectId);
      setArchitectureState({ status: "ready", explanation: res.explanation });
    } catch (err) {
      setArchitectureState({
        status: "error",
        message: err instanceof Error ? err.message : "Failed to explain architecture.",
      });
    }
  }

  function handleJumpToQuestion(id: string) {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "center" });
    setSidebarOpen(false);
  }

  return (
    <div className="flex h-screen bg-paper text-ink dark:bg-paper-dark dark:text-ink-dark">
      <Sidebar
        uploadState={uploadState}
        onFileUpload={handleFileUpload}
        onGithubImport={handleGithubImport}
        files={files}
        selectedFilePath={selectedFilePath}
        onSelectFile={handleSelectFile}
        questionHistory={questionHistory}
        onJumpToQuestion={handleJumpToQuestion}
        isDark={isDark}
        onToggleDark={toggleDark}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        projectReady={projectReady}
        onGenerateReadme={handleGenerateReadme}
        isGeneratingReadme={readmeState?.status === "loading"}
        onShowEndpoints={handleShowEndpoints}
        isLoadingEndpoints={endpointsState?.status === "loading"}
        onShowArchitecture={handleShowArchitecture}
        isLoadingArchitecture={architectureState?.status === "loading"}
      />

      <ChatPanel
        messages={messages}
        isAsking={isAsking}
        projectReady={projectReady}
        isDark={isDark}
        onAsk={handleAsk}
        onOpenSidebar={() => setSidebarOpen(true)}
      />

      {readmeState && (
        <ReadmePanel
          state={readmeState}
          isDark={isDark}
          onClose={() => setReadmeState(null)}
          onRegenerate={handleGenerateReadme}
        />
      )}

      {endpointsState && (
        <EndpointsPanel
          state={endpointsState}
          onClose={() => setEndpointsState(null)}
          onOpenFile={handleSelectFile}
        />
      )}

      {architectureState && (
        <ArchitecturePanel
          state={architectureState}
          isDark={isDark}
          onClose={() => setArchitectureState(null)}
          onRetry={handleShowArchitecture}
        />
      )}

      {!readmeState && !endpointsState && !architectureState && selectedFilePath && projectId && (
        <FilePanel
          projectId={projectId}
          filePath={selectedFilePath}
          isDark={isDark}
          onClose={() => setSelectedFilePath(null)}
        />
      )}
    </div>
  );
}
