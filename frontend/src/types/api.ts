export interface Health {
  status: string;
  index_ready: boolean;
  index_files: Record<string, boolean>;
}

export interface EvidenceSource {
  id?: string | null;
  chunk_id?: number | null;
  source: string;
  page: number;
  text: string;
  similarity: number;
}

export interface Answer {
  query_id: number;
  question: string;
  answer: string;
  sources: EvidenceSource[];
  model: string;
  status: string;
  latency: number;
  retrieval_latency?: number | null;
  generation_latency?: number | null;
  disclaimer?: string | null;
}

export interface MedicalDocument {
  source: string;
  chunks: number;
  indexed_pages: number;
  status: string;
}

export interface QueryStatistics {
  total_queries: number;
  generated_answers: number;
  insufficient_evidence: number;
  average_latency: number | null;
  average_retrieval_latency: number | null;
  average_generation_latency: number | null;
  helpful: number;
  not_helpful: number;
}

export interface Activity {
  id: number;
  status: string;
  created_at: string;
  latency: number | null;
}

export interface DashboardStats {
  medical_pdfs: number;
  indexed_documents: number;
  indexed_chunks: number;
  indexed_pages: number;
  queries: QueryStatistics;
  health: Health;
  recent_activity: Activity[];
}

export interface HistoryItem {
  id: number;
  question: string;
  answer: string;
  sources: EvidenceSource[];
  model: string | null;
  status: string;
  latency: number | null;
  retrieval_latency: number | null;
  generation_latency: number | null;
  feedback: string | null;
  created_at: string;
}
