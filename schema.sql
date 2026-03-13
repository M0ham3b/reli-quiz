PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    book_slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    sort_order INTEGER NOT NULL CHECK (sort_order >= 1),
    language TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    book_id INTEGER NOT NULL,
    chapter_slug TEXT NOT NULL,
    title TEXT NOT NULL,
    sort_order INTEGER NOT NULL CHECK (sort_order >= 1),
    summary TEXT,
    source_version TEXT NOT NULL,
    source_path TEXT UNIQUE NOT NULL,
    source_checksum_sha256 TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(book_id) REFERENCES books(id),
    UNIQUE(book_id, chapter_slug),
    UNIQUE(book_id, sort_order)
);

CREATE TABLE IF NOT EXISTS source_documents (
    id INTEGER PRIMARY KEY,
    chapter_id INTEGER UNIQUE NOT NULL,
    public_id TEXT UNIQUE,
    schema_version INTEGER NOT NULL CHECK (schema_version = 1),
    source_version TEXT NOT NULL,
    source_path TEXT UNIQUE NOT NULL,
    source_checksum_sha256 TEXT NOT NULL,
    raw_markdown TEXT NOT NULL,
    normalized_text TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    FOREIGN KEY(chapter_id) REFERENCES chapters(id)
);

CREATE TABLE IF NOT EXISTS source_segments (
    id INTEGER PRIMARY KEY,
    source_document_id INTEGER NOT NULL,
    public_id TEXT UNIQUE,
    order_index INTEGER NOT NULL CHECK (order_index >= 1),
    heading_level INTEGER NOT NULL CHECK (heading_level IN (1, 2, 3)),
    heading_path TEXT NOT NULL,
    segment_role TEXT NOT NULL CHECK (segment_role IN ('chapter_intro', 'section', 'subsection')),
    markdown_fragment TEXT NOT NULL,
    plain_text TEXT NOT NULL,
    char_count INTEGER NOT NULL CHECK (char_count > 0),
    FOREIGN KEY(source_document_id) REFERENCES source_documents(id),
    UNIQUE(source_document_id, order_index)
);

CREATE TABLE IF NOT EXISTS generation_runs (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    source_document_id INTEGER NOT NULL,
    llm_provider TEXT NOT NULL,
    llm_model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    source_checksum_sha256 TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('succeeded', 'failed', 'partial')),
    created_by TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    notes TEXT,
    FOREIGN KEY(source_document_id) REFERENCES source_documents(id)
);

CREATE TABLE IF NOT EXISTS question_items (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    question_key TEXT,
    revision_no INTEGER NOT NULL CHECK (revision_no >= 1),
    chapter_id INTEGER NOT NULL,
    generation_run_id INTEGER NOT NULL,
    source_document_id INTEGER NOT NULL,
    source_segment_id INTEGER NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('multiple_choice_single', 'free_text')),
    prompt_md TEXT NOT NULL,
    prompt_text TEXT NOT NULL,
    source_excerpt_md TEXT NOT NULL,
    explanation_md TEXT,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    points_max INTEGER NOT NULL DEFAULT 1 CHECK (points_max > 0),
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'needs_edit', 'rejected', 'superseded')),
    reviewed_by TEXT,
    reviewed_at TEXT,
    review_notes TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(chapter_id) REFERENCES chapters(id),
    FOREIGN KEY(generation_run_id) REFERENCES generation_runs(id),
    FOREIGN KEY(source_document_id) REFERENCES source_documents(id),
    FOREIGN KEY(source_segment_id) REFERENCES source_segments(id),
    UNIQUE(question_key, revision_no)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_question_items_active_per_key
ON question_items(question_key)
WHERE question_key IS NOT NULL AND is_active = 1;

CREATE TABLE IF NOT EXISTS question_options (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    question_id INTEGER NOT NULL,
    option_key TEXT NOT NULL CHECK (option_key IN ('A', 'B', 'C', 'D')),
    option_text TEXT NOT NULL,
    is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
    display_order INTEGER NOT NULL CHECK (display_order BETWEEN 1 AND 4),
    feedback_md TEXT,
    FOREIGN KEY(question_id) REFERENCES question_items(id),
    UNIQUE(question_id, option_key),
    UNIQUE(question_id, display_order)
);

CREATE TABLE IF NOT EXISTS reference_answers (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    question_id INTEGER NOT NULL,
    answer_rank INTEGER NOT NULL CHECK (answer_rank >= 1),
    answer_text TEXT NOT NULL,
    normalized_answer TEXT,
    match_mode TEXT NOT NULL CHECK (match_mode IN ('exact_ci', 'keyword_set')),
    min_keyword_hits INTEGER,
    feedback_md TEXT,
    FOREIGN KEY(question_id) REFERENCES question_items(id),
    UNIQUE(question_id, answer_rank),
    CHECK (
        (match_mode = 'exact_ci' AND normalized_answer IS NOT NULL)
        OR (match_mode = 'keyword_set')
    ),
    CHECK (
        (match_mode = 'keyword_set' AND min_keyword_hits IS NOT NULL AND min_keyword_hits >= 1)
        OR (match_mode = 'exact_ci' AND min_keyword_hits IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS reference_answer_keywords (
    id INTEGER PRIMARY KEY,
    reference_answer_id INTEGER NOT NULL,
    keyword TEXT NOT NULL,
    normalized_keyword TEXT NOT NULL,
    is_required INTEGER NOT NULL CHECK (is_required IN (0, 1)),
    keyword_order INTEGER NOT NULL CHECK (keyword_order >= 1),
    FOREIGN KEY(reference_answer_id) REFERENCES reference_answers(id),
    UNIQUE(reference_answer_id, normalized_keyword)
);

CREATE TABLE IF NOT EXISTS question_review_events (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    review_status TEXT NOT NULL CHECK (review_status IN ('approved', 'needs_edit', 'rejected', 'superseded')),
    reviewer_id TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(question_id) REFERENCES question_items(id)
);

CREATE TABLE IF NOT EXISTS quiz_sessions (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    chapter_id INTEGER NOT NULL,
    selection_seed TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('started', 'submitted', 'evaluated', 'abandoned')),
    question_count INTEGER NOT NULL CHECK (question_count >= 1),
    score_awarded INTEGER,
    score_max INTEGER,
    started_at TEXT NOT NULL,
    submitted_at TEXT,
    FOREIGN KEY(chapter_id) REFERENCES chapters(id)
);

CREATE TABLE IF NOT EXISTS quiz_session_items (
    id INTEGER PRIMARY KEY,
    public_id TEXT UNIQUE,
    quiz_session_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    item_order INTEGER NOT NULL CHECK (item_order >= 1),
    points_max INTEGER NOT NULL CHECK (points_max > 0),
    FOREIGN KEY(quiz_session_id) REFERENCES quiz_sessions(id),
    FOREIGN KEY(question_id) REFERENCES question_items(id),
    UNIQUE(quiz_session_id, item_order),
    UNIQUE(quiz_session_id, question_id)
);

CREATE TABLE IF NOT EXISTS quiz_session_answers (
    id INTEGER PRIMARY KEY,
    quiz_session_item_id INTEGER UNIQUE NOT NULL,
    selected_option_id INTEGER,
    free_text_answer TEXT,
    normalized_free_text TEXT,
    matched_reference_answer_id INTEGER,
    evaluation_mode TEXT NOT NULL CHECK (evaluation_mode IN ('multiple_choice_single', 'exact_ci', 'keyword_set')),
    is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
    points_awarded INTEGER NOT NULL CHECK (points_awarded >= 0),
    feedback_md TEXT,
    submitted_at TEXT NOT NULL,
    FOREIGN KEY(quiz_session_item_id) REFERENCES quiz_session_items(id),
    FOREIGN KEY(selected_option_id) REFERENCES question_options(id),
    FOREIGN KEY(matched_reference_answer_id) REFERENCES reference_answers(id),
    CHECK (
        (selected_option_id IS NOT NULL AND free_text_answer IS NULL)
        OR (selected_option_id IS NULL AND free_text_answer IS NOT NULL)
    )
);
