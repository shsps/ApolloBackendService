PRAGMA foreign_keys = ON;

-- users：CLI 登入用
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user',          -- 'admin' | 'user'
  is_active INTEGER NOT NULL DEFAULT 1,       -- 1 = active, 0 = disabled
  created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  last_login TEXT
);

-- punch_credentials：打卡 APP 帳密（密碼需可逆加密後存）
CREATE TABLE IF NOT EXISTS punch_credentials (
  user_id INTEGER PRIMARY KEY,
  punch_account TEXT NOT NULL,
  punch_password_encrypted TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- exclusions：請假/不打卡（合併）
CREATE TABLE IF NOT EXISTS exclusions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  date TEXT NOT NULL,                         -- 'YYYY-MM-DD'
  type TEXT NOT NULL,                         -- 'leave' | 'skip'
  note TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  UNIQUE (user_id, date, type),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- punch_runs：今日是否已執行/避免重複、留存結果
CREATE TABLE IF NOT EXISTS punch_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  date TEXT NOT NULL,                         -- 'YYYY-MM-DD'
  status TEXT NOT NULL,                       -- 'success' | 'fail' | 'skipped'
  reason TEXT,                                -- holiday/leave/skip/disabled/already_punched/ok...
  message TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  UNIQUE (user_id, date),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- audit_logs：操作/除錯/追查用
CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  actor_user_id INTEGER,
  action TEXT NOT NULL,
  result TEXT NOT NULL,                       -- 'success' | 'fail'
  message TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- 簡單的 schema version 控管（migration 版本）
CREATE TABLE IF NOT EXISTS schema_version (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

INSERT OR IGNORE INTO schema_version (version) VALUES (1);