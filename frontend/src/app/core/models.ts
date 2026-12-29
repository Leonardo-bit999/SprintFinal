export type DocStatus = 'pending' | 'processing' | 'completed' | 'error';

export interface User {
  id: string;
  name: string;
  email: string;
}

export interface Doc {
  id: string;
  title: string;
  original_filename: string;
  file_size: number;
  page_count: number | null;
  processing_status: DocStatus;
  created_at: string;
}

export interface RequirementItem {
  description: string;
  category: string;
  source_page: number | null;
}

export interface ImportantDate {
  event: string;
  date: string | null;
  details: string | null;
  source_page: number | null;
}

export interface StageItem {
  name: string;
  description: string;
  deadline: string | null;
  source_page: number | null;
}

export interface Analysis {
  document_title: string | null;
  summary: string;
  objective: string | null;
  eligibility_criteria: string[];
  required_documents: RequirementItem[];
  important_dates: ImportantDate[];
  stages: StageItem[];
  important_information: string[];
}

export interface AnalysisResponse {
  document_id: string;
  model_used: string | null;
  created_at: string;
  analysis: Analysis;
}

export interface TaskItem {
  id: string;
  document_id: string;
  title: string;
  description: string | null;
  due_date: string | null;
  source_page: number | null;
  status: 'pending' | 'completed';
}

export interface TaskGeneration {
  created_count: number;
  total_count: number;
  tasks: TaskItem[];
  message: string;
}

export interface DashboardSummary {
  stats: {
    total_documents: number;
    completed_documents: number;
    pending_documents: number;
    processing_documents: number;
    error_documents: number;
    pending_tasks: number;
    completed_tasks: number;
    overdue_tasks: number;
  };
  upcoming_tasks: {
    id: string;
    document_id: string;
    document_title: string;
    title: string;
    due_date: string;
    source_page: number | null;
    status: 'pending' | 'completed';
  }[];
}

export interface Conversation {
  id: string;
  document_id: string;
  title: string;
}

export interface ChatSource {
  chunk_id: string;
  page_start: number;
  page_end: number;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources: ChatSource[];
  insufficient_context: boolean;
  created_at: string;
}

export interface ChatSend {
  conversation_id: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}
