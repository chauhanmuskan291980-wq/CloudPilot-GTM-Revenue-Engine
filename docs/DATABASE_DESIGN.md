# CloudPilot GTM Revenue Engine

## Database Design

| Property | Value |
|---|---|
| Document | Database Design |
| Version | 1.0 |
| Status | Initial Draft |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migration Tool | Alembic |

---

## 1. Purpose

This document defines the initial database architecture for the CloudPilot GTM Revenue Engine.

The database will support:

- Reliable signal ingestion.
- Company identity management.
- Buying signal normalization.
- Contact management.
- Background job processing.
- Duplicate detection.
- Data provenance and auditability.

The database design prioritizes data integrity, scalability, traceability, and recoverability.

## 2. Core Database Entities

The initial database consists of five primary entities:

1. Companies
2. Ingestion Jobs
3. Raw Signals
4. Signals
5. Contacts

### 2.1 Companies

Stores information about companies identified by the GTM engine.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | Primary Key | Unique company identifier |
| name | VARCHAR(255) | NOT NULL | Company name |
| domain | VARCHAR(255) | UNIQUE | Normalized company domain |
| industry | VARCHAR(100) | NULL | Company industry |
| employee_count | INTEGER | NULL | Estimated employee count |
| funding_stage | VARCHAR(50) | NULL | Funding stage |
| created_at | TIMESTAMP | NOT NULL | Record creation time |
| updated_at | TIMESTAMP | NOT NULL | Last update time |

**Business Rules:**

- Each company should have one canonical record.
- Company domains must be normalized before identity matching.
- Multiple signals can belong to one company.
- Ambiguous identity matches must be reviewed.
- Important company attribute changes should retain their source information.

### 2.2 Ingestion Jobs

Tracks incoming data ingestion and background processing.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | Primary Key | Unique job identifier |
| source_type | VARCHAR(50) | NOT NULL | CSV, API, webhook |
| status | VARCHAR(30) | NOT NULL | Job processing status |
| total_records | INTEGER | DEFAULT 0 | Total input records |
| processed_records | INTEGER | DEFAULT 0 | Successfully processed records |
| failed_records | INTEGER | DEFAULT 0 | Failed records |
| last_completed_batch | INTEGER | DEFAULT 0 | Latest committed batch |
| error_message | TEXT | NULL | Job-level error details |
| created_at | TIMESTAMP | NOT NULL | Job creation time |
| updated_at | TIMESTAMP | NOT NULL | Last update time |

**Possible Job Statuses:**

- PENDING
- PROCESSING
- COMPLETED
- PARTIALLY_FAILED
- FAILED

**Business Rules:**

- Every ingestion job must have a unique identifier.
- Processing progress must be persisted.
- Large jobs should be processed in batches.
- Checkpoint updates must be committed with their corresponding database writes.
- Failed records must remain identifiable for retries and debugging.

### 2.3 Raw Signals

Stores original incoming events before normalization.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | Primary Key | Unique raw signal identifier |
| ingestion_job_id | UUID | Foreign Key | Associated ingestion job |
| source | VARCHAR(100) | NOT NULL | Source of the event |
| source_event_id | VARCHAR(255) | NULL | External event identifier |
| payload | JSONB | NOT NULL | Original incoming payload |
| received_at | TIMESTAMP | NOT NULL | Time the event was received |
| processing_status | VARCHAR(30) | NOT NULL | Processing state |
| error_message | TEXT | NULL | Processing error details |

**Business Rules:**

- Preserve the original incoming payload.
- Never overwrite raw source information during normalization.
- Maintain processing status.
- Store errors for debugging and recovery.
- Use source identity to detect repeated events where possible.

### 2.4 Signals

Stores validated and normalized buying signals.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | Primary Key | Unique signal identifier |
| company_id | UUID | Foreign Key, NULL | Associated company |
| raw_signal_id | UUID | Foreign Key, UNIQUE | Original raw signal |
| signal_type | VARCHAR(100) | NOT NULL | Type of buying signal |
| description | TEXT | NOT NULL | Normalized signal description |
| source_url | TEXT | NULL | Evidence URL |
| occurred_at | TIMESTAMP | NULL | Time the event occurred |
| created_at | TIMESTAMP | NOT NULL | Record creation time |

**Supported Signal Types:**

- HIRING
- FUNDING
- PRODUCT_LAUNCH
- CLOUD_EXPANSION
- PRICING_PAGE_ACTIVITY

**Business Rules:**

- Multiple signals may belong to one company.
- A signal may initially have no associated company.
- Unresolved signals must be retained for later identity matching.
- Duplicate events must not create duplicate normalized signals.
- Every signal should retain its source evidence.

### 2.5 Contacts

Stores individuals associated with companies.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | Primary Key | Unique contact identifier |
| company_id | UUID | Foreign Key | Associated company |
| full_name | VARCHAR(255) | NOT NULL | Contact name |
| job_title | VARCHAR(150) | NULL | Professional designation |
| email | VARCHAR(255) | NULL | Contact email |
| verification_status | VARCHAR(30) | NOT NULL | Email verification state |
| created_at | TIMESTAMP | NOT NULL | Record creation time |
| updated_at | TIMESTAMP | NOT NULL | Last update time |

**Verification Statuses:**

- VERIFIED
- RISKY
- CATCH_ALL
- INVALID
- UNKNOWN

**Business Rules:**

- One company can have multiple contacts.
- Contacts must be associated with a canonical company.
- Contact duplication should be detected.
- Verification status must accurately represent available evidence.

---

## 3. Entity Relationships

| Parent Entity | Child Entity | Relationship |
|---|---|---|
| Companies | Signals | One-to-Many |
| Companies | Contacts | One-to-Many |
| Ingestion Jobs | Raw Signals | One-to-Many |
| Raw Signals | Signals | One-to-Zero-or-One |

### Relationship Explanation

**Companies → Signals**

One company can have multiple buying signals.

Example: TechNova can have hiring, funding, and cloud expansion signals without creating three company records.

**Companies → Contacts**

One company can have multiple decision-makers, such as a CTO, VP Engineering, and FinOps Lead.

**Ingestion Jobs → Raw Signals**

One ingestion job can receive thousands of raw signal records.

**Raw Signals → Signals**

A raw event may produce one normalized signal after successful validation. It may produce none if processing fails or requires further review.

---

## 4. Entity Relationship Diagram

```mermaid
erDiagram
    COMPANIES ||--o{ SIGNALS : has
    COMPANIES ||--o{ CONTACTS : employs
    INGESTION_JOBS ||--o{ RAW_SIGNALS : receives
    RAW_SIGNALS ||--o| SIGNALS : normalizes

    COMPANIES {
        uuid id PK
        string name
        string domain UK
        string industry
        integer employee_count
        string funding_stage
        timestamp created_at
        timestamp updated_at
    }

    INGESTION_JOBS {
        uuid id PK
        string source_type
        string status
        integer total_records
        integer processed_records
        integer failed_records
        integer last_completed_batch
    }

    RAW_SIGNALS {
        uuid id PK
        uuid ingestion_job_id FK
        string source
        string source_event_id
        jsonb payload
        string processing_status
    }

    SIGNALS {
        uuid id PK
        uuid company_id FK
        uuid raw_signal_id FK
        string signal_type
        string description
        string source_url
        timestamp occurred_at
    }

    CONTACTS {
        uuid id PK
        uuid company_id FK
        string full_name
        string job_title
        string email
        string verification_status
    }
```

---

## 5. Data Integrity and Constraints

Database constraints will protect the consistency of stored information.

### 5.1 Primary Keys

Every entity will use a UUID primary key.

This provides globally unique identifiers and avoids relying on sequential IDs when integrating external systems.

### 5.2 Foreign Keys

The following relationships must be enforced:

- `raw_signals.ingestion_job_id` references `ingestion_jobs.id`.
- `signals.company_id` references `companies.id`.
- `signals.raw_signal_id` references `raw_signals.id`.
- `contacts.company_id` references `companies.id`.

### 5.3 Unique Constraints

Initial uniqueness requirements:

- Company domain uniqueness for canonical company records.
- Raw event identity uniqueness within the appropriate source namespace.
- One normalized signal per raw signal.

**Important:** External event identifiers may be missing. In that case, the system needs a carefully designed fallback deduplication strategy.

### 5.4 Database Transactions

Signal processing must use database transactions.

A batch transaction should:

1. Save normalized signals.
2. Update raw signal processing statuses.
3. Update ingestion job progress.
4. Commit all changes together.

If an operation fails before commit, the transaction must roll back.

This prevents checkpoint progress from getting ahead of persisted signal data.

---

## 6. Idempotency and Retry Handling

The ingestion system must safely handle repeated processing.

Example:

A worker processes 500 records and crashes.

When processing resumes, the system must not create duplicate normalized signals.

We will use:

- Stable source event identifiers.
- Database unique constraints.
- Idempotent processing logic.
- Transactional checkpoint updates.
- Retry tracking.

**Checkpointing** remembers where processing stopped.

**Idempotency** makes repeated processing safe.

**Transactions** ensure related database changes are committed atomically.

---

## 7. Data Provenance

The system must retain information about where important data originated.

For example, a company's employee count may be reported differently by its CRM and an enrichment provider.

We should eventually maintain:

| Attribute | Description |
|---|---|
| entity_id | Related company or contact |
| attribute_name | Field being tracked |
| attribute_value | Observed value |
| source | Origin of the information |
| observed_at | When the value was observed |
| confidence | Reliability assessment |

This prevents questionable information from silently overwriting reliable records.

A dedicated provenance table may be introduced in a later release.

---

## 8. Future Database Entities

As the product expands, we will introduce:

| Entity | Purpose |
|---|---|
| Enrichment Runs | Track enrichment requests and costs |
| ICP Scores | Store company qualification scores |
| Contact Verifications | Maintain verification history |
| Research Briefs | Store AI-generated account research |
| Outreach Sequences | Manage follow-up workflows |
| Outreach Messages | Store outbound messages |
| Approvals | Track human approval decisions |
| Activities | Record sales interactions |
| Opportunities | Track deals and pipeline stages |
| Integration Events | Manage external system synchronization |
| Audit Logs | Record important system actions |
| Dead Letter Queue | Retain permanently failed processing tasks |

These are excluded from the initial implementation to keep the first release focused.

---

## 9. Database Indexing Strategy

Indexes will be introduced based on actual query patterns.

Initial candidates:

- `companies.domain`
- `signals.company_id`
- `signals.signal_type`
- `signals.occurred_at`
- `raw_signals.ingestion_job_id`
- `raw_signals.processing_status`
- `contacts.company_id`
- `ingestion_jobs.status`

Indexes should improve lookup and filtering performance without introducing unnecessary write overhead.

---

## 10. Security and Data Management

The database implementation must follow these principles:

- Store credentials in environment variables.
- Never commit `.env` files.
- Use parameterized queries through SQLAlchemy.
- Apply least-privilege database permissions.
- Validate external input before persistence.
- Protect personal contact information.
- Define appropriate retention and deletion policies.
- Maintain audit records for sensitive operations.

---

## 11. Initial Implementation Scope

The first implementation will include:

1. PostgreSQL database setup.
2. SQLAlchemy models for the five core entities.
3. Foreign key relationships.
4. UUID primary keys.
5. Database constraints.
6. Alembic migration setup.
7. Database connection management.
8. Basic automated database tests.

The schema will be managed through version-controlled Alembic migrations.

Manual production schema changes should be avoided.

---

## 12. Open Design Decisions

The following decisions require validation before production:

- Company identity resolution and domain uniqueness.
- External event deduplication when event IDs are missing.
- Unresolved company matching workflow.
- Contact deduplication policy.
- Raw event retention.
- Batch size and retry strategy.
- Index optimization.
- Data deletion and retention policies.

---

## 13. Design Status

**Current status:** Initial database design completed.

**Next milestone:** Implement PostgreSQL models using SQLAlchemy and manage schema changes through Alembic migrations.

The database schema will evolve as functional requirements and real processing behavior become clearer.