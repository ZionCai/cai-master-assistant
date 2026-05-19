export interface Paper {
  id: string;
  title: string;
  authors: string[];
  abstract: string;
  full_text?: string;
  keywords: string[];
  source: string;
  file_type: string;
  year: number | null;
  journal: string | null;
  doi: string | null;
  has_file: boolean;
  full_text_length: number;
}

export interface SearchRequest {
  query: string;
  max_results?: number;
}

export interface PaperUploadResponse {
  id: string;
  title: string;
  file_type: string;
  full_text_length: number;
  message: string;
}

export interface ReviewRequest {
  paper_ids: string[];
  style?: 'academic' | 'concise' | 'detailed';
  focus?: string;
  requirements?: string;
}

export interface PPTGenerateRequest {
  review_content: string;
  title?: string;
  format?: 'html' | 'pptx';
  variant?: 'academic' | 'swiss' | 'dark';
  slide_count?: number;
  include_charts?: boolean;
  include_toc?: boolean;
  include_end?: boolean;
}

export interface PPTResponse {
  ppt_id: string;
  download_url: string;
  message: string;
}

export interface ModifyReviewRequest {
  original_content: string;
  instruction: string;
}

export interface ModifyPPTRequest {
  ppt_id: string;
  instruction: string;
}

export interface TemplateInfo {
  template_id: string | null;
  filename: string | null;
  slide_count: number;
  theme_colors: string[];
  fonts: Record<string, string>;
}
