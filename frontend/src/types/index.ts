export interface User {
  id: number;
  full_name: string;
  username?: string;
  email: string;
  dob?: string;
  role?: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
}

export interface Document {
  id: number;
  original_filename: string;
  content_type: string;
  extraction_status: 'PENDING' | 'EXTRACTING_TEXT' | 'PROCESSING' | 'GENERATING_EMBEDDINGS' | 'STORING_DOCUMENT' | 'TEXT_EXTRACTED' | 'FAILED';
  extraction_progress?: number;
  created_at: string;
}

export interface ChatDocument {
  id: number;
  chat_id: number;
  document_id: number;
  document: Document;
  is_active: boolean;
  status: 'ACTIVE' | 'DETACHED';
}

export interface Citation {
  id: number;
  filename: string;
  chunk_number?: number;
  text?: string;
  distance?: number;
}

export interface Message {
  id: number;
  chat_id: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  response_metadata?: any;
  sources?: Citation[];
  created_at: string;
  isGenerating?: boolean;
  isTyping?: boolean;
}

export interface Chat {
  id: number;
  user_id: number;
  title: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  last_message_at: string | null;
}

export interface ChatWithMessages extends Chat {
  messages: Message[];
}

export interface ComplianceFinding {
  topic: string;
  status: 'COMPLIANT' | 'POTENTIALLY_NON_COMPLIANT' | 'POTENTIALLY_MISSING' | 'INSUFFICIENT_EVIDENCE' | 'UNDETERMINED' | 'NOT_APPLICABLE';
  risk_level: 'HIGH' | 'MEDIUM' | 'LOW' | 'NONE' | 'UNKNOWN';
  presence_status: 'PRESENT_ADEQUATE' | 'PRESENT_INADEQUATE' | 'PRESENT_AMBIGUOUS' | 'ABSENT' | 'EVIDENCE_INSUFFICIENT' | 'NOT_APPLICABLE';
  applicability: 'APPLICABLE' | 'NOT_APPLICABLE' | 'CONDITIONALLY_APPLICABLE' | 'UNKNOWN';
  applicability_conditions: string;
  contract_evidence: string;
  law_evidence: string;
  analysis: string;
  recommendation: string;
  citations: Citation[];
}
