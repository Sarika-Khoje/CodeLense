// Mirrors backend/main.py's Pydantic response models exactly, so a shape
// change on the backend surfaces as a TS error here instead of a silent
// runtime mismatch.

export interface Source {
  file_path: string;
  start_line: number;
  end_line: number;
  function_name: string | null;
  class_name: string | null;
}

export interface UploadResponse {
  project_id: string;
  files_found: number;
  chunks_indexed: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  sources?: Source[];
  isError?: boolean;
}

export interface FileInfo {
  path: string;
  language: string;
}

export interface FileContentResponse {
  path: string;
  language: string;
  content: string;
  line_count: number;
}

export interface ExplainResponse {
  file_path: string;
  language: string;
  line_count: number;
  chunk_count: number;
  explanation: string;
}

export interface ReadmeResponse {
  readme_markdown: string;
}

export interface Issue {
  severity: "high" | "medium" | "low";
  title: string;
  description: string;
  line: number | null;
}

export interface AnalyzeResponse {
  file_path: string;
  issues: Issue[];
}

export interface EndpointInfo {
  method: string;
  path: string;
  file_path: string;
  line: number;
  handler: string | null;
  description: string | null;
}

export interface EndpointsResponse {
  endpoints: EndpointInfo[];
}

export interface ArchitectureResponse {
  explanation: string;
}

export interface FunctionInfo {
  name: string;
  kind: "function" | "method" | "class";
  start_line: number;
  end_line: number;
}

export interface TestGenResponse {
  function_name: string;
  language: string;
  test_code: string;
}
