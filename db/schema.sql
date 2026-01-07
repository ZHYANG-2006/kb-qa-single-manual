-- SQLite schema for KB-QA single manual
-- Note: adjust types/constraints for PostgreSQL if migrating later.

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL, -- USER / KB_ADMIN / SYS_ADMIN
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  last_login_at TEXT
);

CREATE TABLE IF NOT EXISTS manual_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  version_name TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_sha256 TEXT NOT NULL,
  status TEXT NOT NULL,
  parse_meta_json TEXT,
  created_by INTEGER,
  created_at TEXT NOT NULL,
  FOREIGN KEY(created_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  manual_version_id INTEGER NOT NULL,
  chunk_index INTEGER NOT NULL,
  title_path TEXT,
  page_start INTEGER,
  page_end INTEGER,
  anchor TEXT,
  content_text TEXT NOT NULL,
  content_hash TEXT,
  enabled INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  FOREIGN KEY(manual_version_id) REFERENCES manual_versions(id)
);

CREATE INDEX IF NOT EXISTS idx_chunks_version ON chunks(manual_version_id);
CREATE INDEX IF NOT EXISTS idx_chunks_enabled ON chunks(enabled);

CREATE TABLE IF NOT EXISTS faiss_indexes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  manual_version_id INTEGER NOT NULL,
  index_path TEXT NOT NULL,
  idmap_path TEXT NOT NULL,
  embed_model_name TEXT NOT NULL,
  embed_dim INTEGER NOT NULL,
  build_params_json TEXT,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(manual_version_id) REFERENCES manual_versions(id)
);

CREATE TABLE IF NOT EXISTS qa_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  last_active_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS qa_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER,
  user_id INTEGER NOT NULL,
  manual_version_id INTEGER,
  question_text TEXT NOT NULL,
  answer_text TEXT,
  answer_status TEXT NOT NULL, -- OK / REFUSED / ERROR
  latency_ms INTEGER,
  model_name TEXT,
  prompt_tokens INTEGER,
  completion_tokens INTEGER,
  created_at TEXT NOT NULL,
  FOREIGN KEY(session_id) REFERENCES qa_sessions(id),
  FOREIGN KEY(user_id) REFERENCES users(id),
  FOREIGN KEY(manual_version_id) REFERENCES manual_versions(id)
);

CREATE INDEX IF NOT EXISTS idx_qa_user_time ON qa_messages(user_id, created_at);

CREATE TABLE IF NOT EXISTS qa_citations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  qa_message_id INTEGER NOT NULL,
  chunk_id INTEGER NOT NULL,
  score REAL,
  quote_text TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(qa_message_id) REFERENCES qa_messages(id),
  FOREIGN KEY(chunk_id) REFERENCES chunks(id)
);

CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  qa_message_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  vote TEXT NOT NULL, -- UP / DOWN
  comment_text TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(qa_message_id) REFERENCES qa_messages(id),
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS search_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  query_text TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS hot_terms_daily (
  stat_date TEXT NOT NULL,
  window TEXT NOT NULL, -- 24H / 7D
  term TEXT NOT NULL,
  count INTEGER NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY(stat_date, window, term)
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  action TEXT NOT NULL,
  target_type TEXT,
  target_id TEXT,
  detail_json TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);
