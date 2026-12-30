export type User = {
  user_id: number;
  user_name: string;
  user_email: string;
  role_id: number;
};

export type Permission = {
  permission_key: string;
  description: string;
  is_enabled: boolean;
};

export type PermissionOption = {
  permission_id: number;
  permission_key: string;
  description: string | null;
};

export type SearchResult = {
  document_id: number;
  chunk_id: number;
  chunk_index: number;
  filename: string;
  content: string;
  word_count: number;
  cosine_distance: number | null;
  cosine_similarity: number | null;
  keyword_score: number | null;
  rrf_score: number;
};

export type SearchResponse = {
  query: string;
  total_results: number;
  results: SearchResult[];
};

export type Conversation = {
  conversation_id: number;
  title: string | null;
  created_at: string;
  updated_at: string;
};

export type Message = {
  message_id: number;
  conversation_id: number;
  role: "user" | "assistant";
  content: string;
  created_at: string;
};

export type ConversationDetail = Conversation & { messages: Message[] };

export type ChatReply = {
  user_message: Message;
  assistant_message: Message;
  // Every file the search returned, not only the ones the answer relied on.
  sources: string[];
};

export type UploadResult = {
  filename: string;
  status: "ingested" | "unsupported_format" | "failed";
  document_id?: number;
  storage_path?: string;
  error?: string;
  message?: string;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

const TOKEN_KEY = "access-token";
let onSessionExpired = () => {};

export const session = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
  onExpired: (handler: () => void) => {
    onSessionExpired = handler;
  },
};

// FastAPI sends `detail` as a string, or as a list for validation errors.
function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${d.loc?.at(-1) ?? "input"}: ${d.msg}`).join("; ");
  }
  return status >= 500
    ? "The server couldn't complete this request. Check that the API is running, then try again."
    : `Request failed (${status}).`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = session.get();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (typeof init.body === "string") {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...init, headers });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "Can't reach the server. Check your connection.");
  }

  const body = await response.json().catch(() => null);
  if (response.ok) return body as T;

  // Ignore a late 401 from a token that has already been replaced.
  if (response.status === 401 && token && session.get() === token) {
    onSessionExpired();
  }
  throw new ApiError(response.status, errorMessage(body, response.status));
}

const post = <T>(path: string, data: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(data) });

export const api = {
  login: (data: { user_email: string; password: string }) =>
    post<{ access_token: string }>("/auth/login", data),
  setupAdmin: (data: {
    user_name: string;
    user_email: string;
    password: string;
    setup_secret: string;
  }) => post<User>("/auth/setup-admin", data),
  me: () => request<User>("/auth/me"),
  createUser: (data: {
    user_name: string;
    user_email: string;
    password: string;
    role_id: number;
    permission_keys: string[];
  }) => post<User>("/users/new-user", data),
  permissions: (userId: number) => request<Permission[]>(`/users/${userId}/permissions`),
  setPermissions: (
    userId: number,
    permissions: { permission_key: string; is_enabled: boolean }[],
  ) => post<Permission[]>(`/users/${userId}/permissions`, { permissions }),
  permissionOptions: () => request<PermissionOption[]>("/permissions/"),
  search: (query: string, signal?: AbortSignal) =>
    request<SearchResponse>("/rag/search", {
      method: "POST",
      body: JSON.stringify({ query }),
      signal,
    }),
  conversations: () => request<Conversation[]>("/conversations"),
  conversation: (id: number, signal?: AbortSignal) =>
    request<ConversationDetail>(`/conversations/${id}`, { signal }),
  createConversation: (question: string) => post<Conversation>("/conversations", { question }),
  sendMessage: (id: number, content: string) =>
    post<ChatReply>(`/conversations/${id}/messages`, { content }),
  deleteConversation: (id: number) =>
    request<unknown>(`/conversations/${id}`, { method: "DELETE" }),
  upload: async (file: File, permissionIds: number[]) => {
    const form = new FormData();
    form.append("files", file);
    // One entry per file. The backend matches them by position.
    form.append("document_permissions", JSON.stringify([{ permission_ids: permissionIds }]));
    const response = await request<{ results: UploadResult[] }>("/documents/upload", {
      method: "POST",
      body: form,
    });
    return response.results[0];
  },
};
