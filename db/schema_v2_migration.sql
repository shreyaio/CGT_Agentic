BEGIN;

-- papers table additions
ALTER TABLE papers
  ADD COLUMN IF NOT EXISTS specter2_relevance_score float,
  ADD COLUMN IF NOT EXISTS relevance_flagged boolean DEFAULT false,
  ADD COLUMN IF NOT EXISTS fulltext_source text,
  ADD COLUMN IF NOT EXISTS unpaywall_oa_url text,
  ADD COLUMN IF NOT EXISTS fulltext_retrieval_attempted boolean DEFAULT false;

-- codes table additions
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS semantic_support_score float,
  ADD COLUMN IF NOT EXISTS entailment_score float,
  ADD COLUMN IF NOT EXISTS contradiction_score float,
  ADD COLUMN IF NOT EXISTS groundedness_score float,
  ADD COLUMN IF NOT EXISTS epistemic_status text,
  ADD COLUMN IF NOT EXISTS candidate_codes jsonb,
  ADD COLUMN IF NOT EXISTS coding_method text;

-- clusters table additions
ALTER TABLE clusters
  ADD COLUMN IF NOT EXISTS epistemic_distribution jsonb,
  ADD COLUMN IF NOT EXISTS bertopic_top_words text[],
  ADD COLUMN IF NOT EXISTS is_tension_cluster boolean DEFAULT false;

-- new tables
CREATE TABLE IF NOT EXISTS query_expansions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  original_query text,
  include_terms text[],
  exclude_terms text[],
  adjacent_domains text[],
  not_relevant_domains text[],
  constructed_query text,
  llm_model text,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS salience_scores (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  passage_id text REFERENCES chunks(passage_id),
  tfidf_score float,
  keyword_density_score float,
  composite_salience float,
  included boolean,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS isr_genai_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  stage text,
  purpose text,
  llm_model text,
  input_tokens_est integer,
  output_tokens_est integer,
  latency_ms integer,
  created_at timestamptz DEFAULT now()
);

-- reasoning_role column (needed for ISR log clarity)
ALTER TABLE isr_genai_log
  ADD COLUMN IF NOT EXISTS reasoning_role text;

-- groundedness versioning (needed for reproducibility across runs)
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS groundedness_version text DEFAULT 'v2';

-- updated_at for audit trail
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now();

ALTER TABLE clusters
  ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now();

-- epistemic status constraint (allows null for legacy Phase 1 codes)
ALTER TABLE codes
  ADD CONSTRAINT chk_epistemic_status
  CHECK (
    epistemic_status IS NULL OR epistemic_status IN (
      'grounded', 'contested', 'isolated', 'speculative', 'contradicted'
    )
  );

-- indexes
CREATE INDEX IF NOT EXISTS idx_codes_run_id ON codes(run_id);
CREATE INDEX IF NOT EXISTS idx_codes_epistemic_status ON codes(epistemic_status);
CREATE INDEX IF NOT EXISTS idx_salience_scores_run_id ON salience_scores(run_id);
CREATE INDEX IF NOT EXISTS idx_query_expansions_run_id ON query_expansions(run_id);
CREATE INDEX IF NOT EXISTS idx_isr_genai_log_run_id ON isr_genai_log(run_id);
CREATE INDEX IF NOT EXISTS idx_papers_relevance_flagged ON papers(relevance_flagged);

COMMIT;
