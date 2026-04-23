/* ── TypeScript types mirroring Python Pydantic schemas ── */

export enum TaskStatus {
  PENDING = 'pending',
  IN_PROGRESS = 'in_progress',
  COMPLETED = 'completed',
  FAILED = 'failed',
  NEEDS_RETRY = 'needs_retry',
}

export enum AgentRole {
  PLANNER = 'planner',
  RETRIEVER = 'retriever',
  EXECUTOR = 'executor',
  VALIDATOR = 'validator',
}

export enum ValidationVerdict {
  PASS = 'pass',
  FAIL = 'fail',
  PARTIAL = 'partial',
}

export interface SubTask {
  id: string;
  title: string;
  description: string;
  depends_on: string[];
  agent: AgentRole;
  status: TaskStatus;
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown>;
  retry_count: number;
  error: string | null;
}

export interface ExecutionPlan {
  plan_id: string;
  query: string;
  objective: string;
  sub_tasks: SubTask[];
  created_at: string;
}

export interface ExecutionResult {
  sub_task_id: string;
  success: boolean;
  output: unknown;
  error: string | null;
  duration_ms: number;
}

export interface ValidationResult {
  sub_task_id: string;
  verdict: ValidationVerdict;
  score: number;
  issues: string[];
  suggestions: string[];
  should_retry: boolean;
}

export interface QueryRequest {
  query: string;
  context?: Record<string, unknown>;
  session_id?: string | null;
}

export interface QueryResponse {
  session_id: string;
  query: string;
  answer: string;
  plan: ExecutionPlan | null;
  execution_results: ExecutionResult[];
  validation_results: ValidationResult[];
  total_duration_ms: number;
  metadata: Record<string, unknown>;
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
}

export interface SessionInfo {
  id: string;
  query: string;
  final_answer: string;
  status: string;
  total_duration_ms: number;
  created_at: string;
}

export interface MemoryEntry {
  id: string;
  session_id: string;
  role: string;
  content: string;
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface SessionMemory {
  session_id: string;
  short_term: MemoryEntry[];
  long_term: MemoryEntry[];
}

/* ── UI state types ── */

export type PipelineStage =
  | 'idle'
  | 'planning'
  | 'retrieving'
  | 'executing'
  | 'validating'
  | 'synthesizing'
  | 'completed'
  | 'error';

export interface ConversationMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  response?: QueryResponse;
  isLoading?: boolean;
}
