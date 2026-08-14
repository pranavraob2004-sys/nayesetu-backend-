-- Clean structured schema for crawl-first ingestion
-- This schema keeps the backend-friendly table names while adding raw crawl tracking.

SET FOREIGN_KEY_CHECKS = 0;

DROP VIEW IF EXISTS v_legal_rag;
DROP VIEW IF EXISTS v_constitution_rag;

DROP TABLE IF EXISTS provision_clauses;
DROP TABLE IF EXISTS cross_references;
DROP TABLE IF EXISTS embeddings;
DROP TABLE IF EXISTS source_pages;
DROP TABLE IF EXISTS crawl_runs;
DROP TABLE IF EXISTS provisions;
DROP TABLE IF EXISTS structural_units;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS chat_history;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS amendments;
DROP TABLE IF EXISTS amendment_changes;
DROP TABLE IF EXISTS sub_provisions;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE documents (
  document_id BIGINT NOT NULL AUTO_INCREMENT,
  title VARCHAR(255) NOT NULL,
  short_name VARCHAR(100) NOT NULL,
  slug VARCHAR(120) NOT NULL,
  document_type ENUM('constitution','act','code') NOT NULL,
  law_category VARCHAR(80) DEFAULT NULL,
  year SMALLINT DEFAULT NULL,
  jurisdiction VARCHAR(100) NOT NULL DEFAULT 'India',
  source_url VARCHAR(600) DEFAULT NULL,
  source_domain VARCHAR(120) DEFAULT NULL,
  effective_from DATE DEFAULT NULL,
  status ENUM('active','repealed','draft') NOT NULL DEFAULT 'active',
  crawl_status ENUM('pending','crawled','parsed','loaded','error') NOT NULL DEFAULT 'pending',
  last_crawled_at DATETIME DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (document_id),
  UNIQUE KEY uniq_documents_short_name (short_name),
  UNIQUE KEY uniq_documents_slug (slug),
  KEY idx_documents_type_category (document_type, law_category),
  KEY idx_documents_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE crawl_runs (
  crawl_run_id BIGINT NOT NULL AUTO_INCREMENT,
  document_id BIGINT DEFAULT NULL,
  run_label VARCHAR(120) DEFAULT NULL,
  seed_url VARCHAR(600) NOT NULL,
  crawl_scope VARCHAR(120) NOT NULL DEFAULT 'single-act',
  status ENUM('running','completed','failed','partial') NOT NULL DEFAULT 'running',
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at DATETIME DEFAULT NULL,
  pages_fetched INT NOT NULL DEFAULT 0,
  pages_parsed INT NOT NULL DEFAULT 0,
  errors_count INT NOT NULL DEFAULT 0,
  notes TEXT DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (crawl_run_id),
  KEY idx_crawl_runs_document (document_id),
  KEY idx_crawl_runs_status (status),
  CONSTRAINT fk_crawl_runs_document
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE source_pages (
  source_page_id BIGINT NOT NULL AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  crawl_run_id BIGINT DEFAULT NULL,
  page_url VARCHAR(600) NOT NULL,
  page_type ENUM('landing','chapter_list','sections_list','section_detail','overview','faq','comparison','other') NOT NULL DEFAULT 'other',
  page_title VARCHAR(255) DEFAULT NULL,
  http_status SMALLINT DEFAULT NULL,
  content_hash CHAR(64) DEFAULT NULL,
  raw_html_path VARCHAR(600) DEFAULT NULL,
  raw_json_path VARCHAR(600) DEFAULT NULL,
  parsed_json_path VARCHAR(600) DEFAULT NULL,
  parse_status ENUM('pending','parsed','failed') NOT NULL DEFAULT 'pending',
  fetched_at DATETIME DEFAULT NULL,
  parsed_at DATETIME DEFAULT NULL,
  notes TEXT DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (source_page_id),
  UNIQUE KEY uniq_source_pages_url (page_url),
  KEY idx_source_pages_document (document_id),
  KEY idx_source_pages_run (crawl_run_id),
  KEY idx_source_pages_type (page_type),
  CONSTRAINT fk_source_pages_document
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_source_pages_run
    FOREIGN KEY (crawl_run_id) REFERENCES crawl_runs(crawl_run_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE structural_units (
  unit_id BIGINT NOT NULL AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  parent_unit_id BIGINT DEFAULT NULL,
  source_page_id BIGINT DEFAULT NULL,
  unit_type ENUM('part','chapter','book','title','division','schedule','appendix','section_group') NOT NULL,
  unit_number VARCHAR(50) DEFAULT NULL,
  unit_roman VARCHAR(20) DEFAULT NULL,
  unit_title VARCHAR(255) NOT NULL,
  unit_summary TEXT DEFAULT NULL,
  source_url VARCHAR(600) DEFAULT NULL,
  source_anchor VARCHAR(120) DEFAULT NULL,
  start_provision_number VARCHAR(50) DEFAULT NULL,
  end_provision_number VARCHAR(50) DEFAULT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  status ENUM('active','omitted','repealed','substituted') NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (unit_id),
  UNIQUE KEY uniq_units_document_type_number (document_id, unit_type, unit_number),
  KEY idx_units_parent (parent_unit_id),
  KEY idx_units_document (document_id),
  KEY idx_units_source_page (source_page_id),
  KEY idx_units_type_sort (unit_type, sort_order),
  CONSTRAINT fk_units_document
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_units_parent
    FOREIGN KEY (parent_unit_id) REFERENCES structural_units(unit_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_units_source_page
    FOREIGN KEY (source_page_id) REFERENCES source_pages(source_page_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE provisions (
  provision_id BIGINT NOT NULL AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  unit_id BIGINT DEFAULT NULL,
  source_page_id BIGINT DEFAULT NULL,
  provision_type ENUM('article','section') NOT NULL,
  provision_number VARCHAR(50) NOT NULL,
  provision_title VARCHAR(500) NOT NULL,
  provision_text LONGTEXT NOT NULL,
  provision_summary TEXT DEFAULT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  html_anchor VARCHAR(120) DEFAULT NULL,
  source_url VARCHAR(600) DEFAULT NULL,
  effective_from DATE DEFAULT NULL,
  status ENUM('active','omitted','repealed','substituted','draft') NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (provision_id),
  UNIQUE KEY uniq_provision (document_id, provision_type, provision_number),
  KEY idx_provisions_document_type (document_id, provision_type),
  KEY idx_provisions_unit (unit_id),
  KEY idx_provisions_status (status),
  KEY idx_provisions_source_page (source_page_id),
  FULLTEXT KEY ft_provisions_search (provision_title, provision_text),
  CONSTRAINT fk_provisions_document
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_provisions_unit
    FOREIGN KEY (unit_id) REFERENCES structural_units(unit_id)
    ON DELETE SET NULL,
  CONSTRAINT fk_provisions_source_page
    FOREIGN KEY (source_page_id) REFERENCES source_pages(source_page_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE provision_clauses (
  clause_id BIGINT NOT NULL AUTO_INCREMENT,
  provision_id BIGINT NOT NULL,
  clause_type ENUM('clause','subclause','proviso','exception','illustration','note') NOT NULL DEFAULT 'clause',
  clause_label VARCHAR(50) DEFAULT NULL,
  clause_number VARCHAR(50) DEFAULT NULL,
  clause_text LONGTEXT NOT NULL,
  raw_html LONGTEXT DEFAULT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  source_anchor VARCHAR(120) DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (clause_id),
  KEY idx_clauses_provision (provision_id),
  KEY idx_clauses_type_sort (clause_type, sort_order),
  FULLTEXT KEY ft_clauses_text (clause_text),
  CONSTRAINT fk_clauses_provision
    FOREIGN KEY (provision_id) REFERENCES provisions(provision_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE cross_references (
  reference_id BIGINT NOT NULL AUTO_INCREMENT,
  source_provision_id BIGINT NOT NULL,
  target_provision_id BIGINT DEFAULT NULL,
  reference_text VARCHAR(255) DEFAULT NULL,
  reference_type ENUM('internal','external','amendment','history') NOT NULL DEFAULT 'internal',
  source_page_id BIGINT DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (reference_id),
  KEY idx_cross_refs_source (source_provision_id),
  KEY idx_cross_refs_target (target_provision_id),
  KEY idx_cross_refs_source_page (source_page_id),
  CONSTRAINT fk_cross_refs_source
    FOREIGN KEY (source_provision_id) REFERENCES provisions(provision_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_cross_refs_target
    FOREIGN KEY (target_provision_id) REFERENCES provisions(provision_id)
    ON DELETE SET NULL,
  CONSTRAINT fk_cross_refs_source_page
    FOREIGN KEY (source_page_id) REFERENCES source_pages(source_page_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE embeddings (
  embedding_id BIGINT NOT NULL AUTO_INCREMENT,
  source_type ENUM('provision','clause') NOT NULL,
  provision_id BIGINT NOT NULL,
  clause_id BIGINT DEFAULT NULL,
  embedding_model VARCHAR(100) DEFAULT NULL,
  source_checksum CHAR(64) DEFAULT NULL,
  vector LONGBLOB NOT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (embedding_id),
  UNIQUE KEY uniq_embedding_source (source_type, provision_id, clause_id, embedding_model),
  KEY idx_embeddings_provision (provision_id),
  KEY idx_embeddings_clause (clause_id),
  CONSTRAINT fk_embeddings_provision
    FOREIGN KEY (provision_id) REFERENCES provisions(provision_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_embeddings_clause
    FOREIGN KEY (clause_id) REFERENCES provision_clauses(clause_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users (
  user_id BIGINT NOT NULL AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  UNIQUE KEY uniq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE chat_history (
  history_id BIGINT NOT NULL AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  question TEXT NOT NULL,
  answer LONGTEXT NOT NULL,
  provisions_json LONGTEXT DEFAULT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (history_id),
  KEY idx_chat_user_created (user_id, created_at),
  CONSTRAINT fk_chat_history_user
    FOREIGN KEY (user_id) REFERENCES users(user_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE amendments (
  amendment_id BIGINT NOT NULL AUTO_INCREMENT,
  document_id BIGINT NOT NULL,
  amendment_name VARCHAR(255) DEFAULT NULL,
  year SMALLINT DEFAULT NULL,
  effective_date DATE DEFAULT NULL,
  PRIMARY KEY (amendment_id),
  KEY idx_amendments_document (document_id),
  CONSTRAINT fk_amendments_document
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE amendment_changes (
  change_id BIGINT NOT NULL AUTO_INCREMENT,
  amendment_id BIGINT NOT NULL,
  provision_id BIGINT NOT NULL,
  change_type ENUM('inserted','substituted','omitted') NOT NULL,
  old_text LONGTEXT DEFAULT NULL,
  new_text LONGTEXT DEFAULT NULL,
  PRIMARY KEY (change_id),
  KEY idx_amendment_changes_amendment (amendment_id),
  KEY idx_amendment_changes_provision (provision_id),
  CONSTRAINT fk_amendment_changes_amendment
    FOREIGN KEY (amendment_id) REFERENCES amendments(amendment_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_amendment_changes_provision
    FOREIGN KEY (provision_id) REFERENCES provisions(provision_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sub_provisions (
  sub_provision_id BIGINT NOT NULL AUTO_INCREMENT,
  provision_id BIGINT NOT NULL,
  sub_number VARCHAR(50) NOT NULL,
  sub_text LONGTEXT NOT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (sub_provision_id),
  UNIQUE KEY uniq_sub_provision (provision_id, sub_number),
  KEY idx_sub_provisions_provision (provision_id),
  CONSTRAINT fk_sub_provisions_provision
    FOREIGN KEY (provision_id) REFERENCES provisions(provision_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE VIEW v_constitution_rag AS
SELECT
  p.provision_id AS provision_id,
  p.provision_number AS provision_number,
  p.provision_title AS provision_title,
  su.unit_number AS part_number,
  CONCAT(
    CASE
      WHEN p.provision_type = 'article' THEN CONCAT('Article ', p.provision_number)
      ELSE CONCAT('Section ', p.provision_number)
    END,
    ' - ',
    IFNULL(p.provision_title, ''),
    '\n\n',
    IFNULL(p.provision_text, ''),
    '\n\n',
    IFNULL(GROUP_CONCAT(CONCAT('(', sp.sub_number, ') ', sp.sub_text) ORDER BY sp.sort_order SEPARATOR '\n'), '')
  ) AS rag_text
FROM provisions p
LEFT JOIN structural_units su ON su.unit_id = p.unit_id
LEFT JOIN sub_provisions sp ON sp.provision_id = p.provision_id
WHERE p.provision_type = 'article'
GROUP BY p.provision_id;

CREATE VIEW v_legal_rag AS
SELECT
  p.provision_id AS provision_id,
  p.document_id AS document_id,
  d.short_name AS document_short_name,
  d.title AS document_title,
  p.provision_type AS provision_type,
  p.provision_number AS provision_number,
  p.provision_title AS provision_title,
  su.unit_type AS unit_type,
  su.unit_number AS unit_number,
  su.unit_title AS unit_title,
  CONCAT(
    CASE
      WHEN p.provision_type = 'article' THEN CONCAT('Article ', p.provision_number)
      ELSE CONCAT('Section ', p.provision_number)
    END,
    ' - ',
    IFNULL(p.provision_title, ''),
    '\n\n',
    IFNULL(p.provision_text, ''),
    '\n\n',
    IFNULL(GROUP_CONCAT(CONCAT('(', sp.sub_number, ') ', sp.sub_text) ORDER BY sp.sort_order SEPARATOR '\n'), '')
  ) AS rag_text
FROM provisions p
JOIN documents d ON d.document_id = p.document_id
LEFT JOIN structural_units su ON su.unit_id = p.unit_id
LEFT JOIN sub_provisions sp ON sp.provision_id = p.provision_id
GROUP BY p.provision_id;
