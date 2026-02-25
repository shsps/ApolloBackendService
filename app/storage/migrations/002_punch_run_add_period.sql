PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;

-- 1) 建新表（含 period，並調整 UNIQUE）
CREATE TABLE IF NOT EXISTS punch_runs_new (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  date TEXT NOT NULL,
  period TEXT NOT NULL,                       -- 'morning' | 'evening'
  status TEXT NOT NULL,                       -- 'success' | 'fail' | 'skipped'
  reason TEXT,
  message TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  UNIQUE (user_id, date, period),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 2) 搬資料：舊表沒有 period，一律視為 morning
INSERT INTO punch_runs_new (id, user_id, date, period, status, reason, message, created_at)
SELECT id, user_id, date, 'morning', status, reason, message, created_at
FROM punch_runs;

-- 3) 換表
DROP TABLE punch_runs;
ALTER TABLE punch_runs_new RENAME TO punch_runs;

-- 4) 記錄 schema 版本（✅你要求加入在 002 檔案內）
INSERT OR IGNORE INTO schema_version (version) VALUES (2);

COMMIT;
PRAGMA foreign_keys=ON;