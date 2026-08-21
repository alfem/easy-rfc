export interface User {
  id: number;
  username: string;
  email: string;
  is_admin: boolean;
  source: string;
}

export interface DocumentSummary {
  id: number;
  title: string;
  source_type: string;
  repo_id: number | null;
  source_path: string | null;
  group_id: number | null;
  deadline: string | null;
  debate_closed: boolean;
  created_at: string;
}

export interface DocumentDetail extends DocumentSummary {
  content: string;
}

export interface Comment {
  id: number;
  document_id: number;
  author_id: number;
  author_username: string;
  parent_id: number | null;
  anchor_start: number | null;
  anchor_end: number | null;
  anchor_text: string | null;
  body: string;
  created_at: string;
}

export interface Group {
  id: number;
  name: string;
  description: string;
  members: User[];
}

export interface Repo {
  id: number;
  name: string;
  url: string;
  username: string;
  last_synced_at: string | null;
}
