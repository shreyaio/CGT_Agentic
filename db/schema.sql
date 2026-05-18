-- Run this once in Supabase SQL Editor to set up the schema. Do not run twice without dropping tables first.

-- Enable pgvector
create extension if not exists vector;

-- Papers
create table if not exists papers (
  id uuid primary key default gen_random_uuid(),
  openalex_id text unique not null,
  title text,
  abstract text,
  year integer,
  citation_count integer,
  doi text,
  is_oa boolean,
  is_in_doaj boolean,
  fulltext_status text,  -- 'downloaded', 'download_failed', 'abstract_only'
  local_pdf_path text,
  authors jsonb,         -- [{name, institution}]
  concepts jsonb,        -- [{label, score}]
  keywords text[],
  journal text,
  query_tag text,
  run_id text,
  ingested_at timestamptz default now()
);

-- Chunks
create table if not exists chunks (
  id uuid primary key default gen_random_uuid(),
  paper_id uuid references papers(id) on delete cascade,
  passage_id text unique not null,  -- {paper_id}_{chunk_index}
  chunk_index integer,
  text text not null,
  embedding vector(768),
  embedding_model text,             -- track fallback usage
  page_number integer,              -- null for abstract chunks
  chunk_source text,                -- 'fulltext' or 'abstract'
  run_id text,
  created_at timestamptz default now()
);

-- Index for pgvector similarity search (using IVFFlat with cosine operations)
create index if not exists chunks_embedding_idx on chunks using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- Codes
create table if not exists codes (
  id uuid primary key default gen_random_uuid(),
  passage_id text references chunks(passage_id) on delete cascade,
  paper_id uuid references papers(id) on delete cascade,
  verbatim_quote text,
  code text not null,
  reasoning text,
  confidence float,
  in_vivo boolean,
  self_consistency_applied boolean default false,
  groundedness_status text default 'pending',  -- 'pending', 'verified', 'rejected'
  flagged_for_review boolean default false,
  cluster_id uuid,           -- set after clustering (references clusters(id) - added below)
  run_id text,
  created_at timestamptz default now()
);

-- Groundedness log
create table if not exists groundedness_log (
  id uuid primary key default gen_random_uuid(),
  code_id uuid references codes(id) on delete cascade,
  quote_verified boolean,
  entailment_result boolean,
  entailment_confidence float,
  rejection_reason text,
  explanation text,
  final_status text,
  run_id text,
  created_at timestamptz default now()
);

-- Clusters
create table if not exists clusters (
  id uuid primary key default gen_random_uuid(),
  cluster_index integer,  -- HDBSCAN label
  cluster_label text,
  coherence_score float,
  member_count integer,
  member_code_ids uuid[],
  representative_code text,
  key_themes text[],
  memo jsonb,             -- full structured memo
  parent_cluster_id uuid references clusters(id) on delete set null, -- set if this is a split sub-cluster
  is_noise boolean default false,
  flagged_for_review boolean default false,
  run_id text,
  created_at timestamptz default now()
);

-- Add foreign key constraint from codes to clusters now that clusters exists
alter table codes add constraint fk_codes_cluster_id foreign key (cluster_id) references clusters(id) on delete set null;

-- Human review queue
create table if not exists human_review_queue (
  id uuid primary key default gen_random_uuid(),
  item_type text,   -- 'code', 'cluster', 'paper'
  item_id text,     -- UUID or passage_id
  reason text,
  context jsonb,    -- relevant data for the reviewer
  status text default 'pending',  -- 'pending', 'accepted', 'rejected', 'merged'
  reviewer_note text,
  run_id text,
  created_at timestamptz default now()
);

-- Run metadata
create table if not exists runs (
  id text primary key,
  query text,
  query_tag text,
  paper_count integer,
  chunk_count integer,
  code_count integer,
  verified_code_count integer,
  cluster_count integer,
  noise_code_count integer,
  settings jsonb,  -- snapshot of config/settings.py at run time
  status text,     -- 'running', 'complete', 'error', 'paused'
  created_at timestamptz default now(),
  completed_at timestamptz
);
