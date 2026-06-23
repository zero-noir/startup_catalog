const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json() as Promise<T>;
}

export type Agent = {
  id: string;
  title: string;
  domain: string;
  path: string;
  excerpt: string;
  source: string;
  capability_tags: string[];
  good_for: string[];
  artifact_type?: string;
};

export type WorkflowStep = {
  title: string;
  owner: string;
  action: string;
  output: string;
};

export type ExecutionEvent = {
  event: string;
  target: string;
  payload: string;
};

export type IntegrationHook = {
  name: string;
  status: string;
  requires: string[];
  use_case: string;
};

export type ComposeResponse = {
  objective: string;
  ai_mode: string;
  selected_agents: Agent[];
  workflow_steps: WorkflowStep[];
  execution_events: ExecutionEvent[];
  integration_hooks: IntegrationHook[];
  operating_risks: string[];
  success_metrics: string[];
  handoff_brief: string;
  yaml_export: string;
};

export type HealthResponse = {
  ok: boolean;
  app: string;
  agents: number;
  ai_enabled: boolean;
  domains: string[];
};

export const api = {
  health: () => request<HealthResponse>('/api/health'),
  agents: () => request<Agent[]>('/api/agents'),
  compose: (payload: { objective: string; agent_ids: string[]; constraints: string; output_format?: string }) =>
    request<ComposeResponse>('/api/compose', { method: 'POST', body: JSON.stringify(payload) }),
  exportYaml: (payload: Record<string, unknown>) => request<{ yaml: string }>('/api/export/yaml', { method: 'POST', body: JSON.stringify({ payload }) })
};
