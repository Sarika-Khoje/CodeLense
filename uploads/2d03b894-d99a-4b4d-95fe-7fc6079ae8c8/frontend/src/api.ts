import type {
  AnalyzeResponse,
  ArchitectureResponse,
  ChatResponse,
  EndpointsResponse,
  ExplainResponse,
  FileContentResponse,
  FileInfo,
  FunctionInfo,
  ReadmeResponse,
  TestGenResponse,
  UploadResponse,
} from "./types";

// Change this if your backend runs somewhere other than localhost:8000.
const API_BASE = "http://localhost:8000";

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {
    // response wasn't JSON -- fall through to generic message
  }
  return `Request failed (${res.status})`;
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function uploadProject(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/upload`, { method: "POST", body: formData });
  return handle(res);
}

export async function uploadFromGithub(repoUrl: string): Promise<UploadResponse> {
  const res = await fetch(`${API_BASE}/upload-from-github`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_url: repoUrl }),
  });
  return handle(res);
}

export async function askQuestion(
  projectId: string,
  question: string
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId, question }),
  });
  return handle(res);
}

export async function listFiles(projectId: string): Promise<FileInfo[]> {
  const res = await fetch(`${API_BASE}/projects/${projectId}/files`);
  return handle(res);
}

export async function getFileContent(
  projectId: string,
  path: string
): Promise<FileContentResponse> {
  const res = await fetch(
    `${API_BASE}/projects/${projectId}/file?path=${encodeURIComponent(path)}`
  );
  return handle(res);
}

export async function explainFile(
  projectId: string,
  filePath: string
): Promise<ExplainResponse> {
  const res = await fetch(`${API_BASE}/explain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId, file_path: filePath }),
  });
  return handle(res);
}

export async function analyzeFile(
  projectId: string,
  filePath: string
): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId, file_path: filePath }),
  });
  return handle(res);
}

export async function generateReadme(projectId: string): Promise<ReadmeResponse> {
  const res = await fetch(`${API_BASE}/generate-readme`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId }),
  });
  return handle(res);
}

export async function getEndpoints(projectId: string): Promise<EndpointsResponse> {
  const res = await fetch(`${API_BASE}/projects/${projectId}/endpoints`);
  return handle(res);
}

export async function getArchitectureExplanation(
  projectId: string
): Promise<ArchitectureResponse> {
  const res = await fetch(`${API_BASE}/architecture`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId }),
  });
  return handle(res);
}

export async function listFunctions(
  projectId: string,
  filePath: string
): Promise<FunctionInfo[]> {
  const res = await fetch(
    `${API_BASE}/projects/${projectId}/functions?file_path=${encodeURIComponent(filePath)}`
  );
  return handle(res);
}

export async function generateUnitTest(
  projectId: string,
  filePath: string,
  startLine: number,
  endLine: number
): Promise<TestGenResponse> {
  const res = await fetch(`${API_BASE}/generate-test`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      project_id: projectId,
      file_path: filePath,
      start_line: startLine,
      end_line: endLine,
    }),
  });
  return handle(res);
}
