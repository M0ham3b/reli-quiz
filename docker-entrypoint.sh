#!/bin/sh
set -e

DB_PATH="${QUIZ_DB_PATH:-/data/quiz.sqlite3}"

# Seed demo data if database doesn't exist
if [ ! -f "$DB_PATH" ]; then
  echo "Initializing database with demo content..."
  python -c "
from pathlib import Path
from datetime import datetime, timezone
from admin_generate_questions import AdminQuestionGenerator, DemoLLMProvider
from persistence import get_db_connection

db_path = Path('$DB_PATH')
source_path = Path('/app/source-material')

# Generate questions from source material
generator = AdminQuestionGenerator(
    db_path=db_path,
    provider=DemoLLMProvider(),
    created_by='docker-init',
)
summary = generator.run(source_path)

# Auto-approve all pending questions for demo
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
with get_db_connection(db_path) as conn:
    rows = conn.execute(
        \"\"\"SELECT id FROM question_items WHERE review_status = 'pending' AND is_active = 1\"\"\"
    ).fetchall()
    for row in rows:
        conn.execute(
            \"\"\"UPDATE question_items SET review_status = 'approved', reviewed_by = 'docker-init', reviewed_at = ?, updated_at = ? WHERE id = ?\"\"\",
            (now, now, row['id']),
        )
        conn.execute(
            \"\"\"INSERT INTO question_review_events (question_id, review_status, reviewer_id, notes, created_at) VALUES (?, 'approved', 'docker-init', 'Auto-approved on container start.', ?)\"\"\",
            (row['id'], now),
        )

print(f'Seeded {summary[\"questions_inserted\"]} questions, approved {len(rows)}')
"
  echo "Database ready."
fi

exec python api_main.py
