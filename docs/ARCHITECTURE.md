# CloudPilot GTM Revenue Engine
# Database Design

**Version:** 1.0  
**Status:** Initial Draft  
**Database:** PostgreSQL

## 1. Purpose

This document defines the initial database structure for the CloudPilot GTM Revenue Engine.

The database must support reliable signal ingestion, company identity management, contact association, background processing, and future GTM workflows.

The design prioritizes:

- Data integrity.
- Traceability and data provenance.
- Duplicate prevention.
- Reliable processing and recovery.
- Clear relationships between entities.
- Future extensibility.

## 2. Core Database Entities

The initial release contains five primary entities.

### 2.1 Companies

Stores the identity and business information of companies being evaluated.

| Column | Description |
|---|---|
| id | Unique company identifier |
| name | Company name |
| domain | Primary company domain |
| industry | Business industry |
| employee_count | Estimated employee count |
| funding_stage | Latest known funding stage |
| created_at | Record creation timestamp |
| updated_at | Last update timestamp |

**Business rules:**

- A company should have one canonical database record.
- Domain normalization is required before matching.
- Multiple signals must be associated with the same company.
- Uncertain identity matches require human review.
- Changes to important company attributes should preserve source provenance.

### 2.2 Raw Signals

Stores the original incoming event before business-level normalization.

| Column | Description |
|---|---|
| id | Unique raw signal identifier |
| ingestion_job_id | Associated ingestion job |
| source | Origin of the incoming event |
| source_event_id | Original event identifier, when available |
| payload | Original JSON payload |
| received_at | Time received |
| processing_status | Processing state |
| error_message | Processing failure details, if any |

**Business rules:**

- Preserve the original payload.
- Do not overwrite the original event during normalization.
- Record processing failures.
- Retain source information for auditing and debugging.

### 2.3 Signals

Stores validated and normalized buying signals.

| Column | Description |
|---|---|
| id | Unique signal identifier |
| company_id | Associated company |
| raw_signal_id | Original raw signal reference |
| signal_type | Hiring, funding, product launch, etc. |
| description | Normalized signal description |
| source_url | Evidence URL |
| occurred_at | Time the event occurred |
| created_at | Time the normalized record was created |

**Business rules:**

- A signal may be associated with a company after identity resolution.
- Multiple signals can belong to one company.
- Signals without a confirmed company match must remain available for later resolution.
- Duplicate events must not create duplicate normalized signals.
- Source evidence should be retained.

### 2.4 Ingestion Jobs

Tracks the processing lifecycle of uploaded files and incoming batches.

| Column | Description |
|---|---|
| id | Unique job identifier |
| source_type | CSV, API, webhook |
| status | Pending, processing, completed, failed |
| total_records | Total input records |
| processed_records | Successfully processed records |
| failed_records | Records that failed processing |
| last_completed_batch | Latest committed batch number |
| error_message | Job-level failure details |
| created_at | Job creation timestamp |
| updated_at | Last progress update |

**Business rules:**

- Every ingestion job has a unique identifier.
- Job progress must be persisted.
- Batch processing should support safe recovery.
- Signal writes and checkpoint updates should occur in one database transaction.
- Failed records should remain identifiable and recoverable.

### 2.5 Contacts

Stores individuals associated with companies.

| Column | Description |
|---|---|
| id | Unique contact identifier |
| company_id | Associated company |
| full_name | Contact's name |
| job_title | Professional role |
| email | Contact email |
| verification_status | Verified, risky, catch-all, invalid, unknown |
| created_at | Record creation timestamp |
| updated_at | Last update timestamp |

**Business rules:**

- A company can have multiple contacts.
- Contacts should be associated with a canonical company record.
- Email verification status must not imply certainty beyond the verification evidence.
- Duplicate contacts should be detected.

## 3. Entity Relationships

The initial relationships are:

| Parent entity | Child entity | Relationship |
|---|---|---|
| Companies | Signals | One-to-many |
| Companies | Contacts | One-to-many |
| Ingestion Jobs | Raw Signals | One-to-many |
| Raw Signals | Signals | One-to-zero-or-one |

A raw signal may not produce a normalized signal if validation or company matching requires further review.

A normalized signal may initially have a nullable company reference while identity resolution is pending.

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

## 5. Data Integrity and Reliability

### 5.1 Unique Constraints

Potential constraints include:

- Canonical company domain uniqueness, subject to identity-resolution rules.
- Unique source event identifiers within the appropriate source namespace.
- Unique normalized signal references to their raw events.
- Appropriate contact deduplication constraints.

Nullable identifiers require special handling because missing external IDs cannot safely identify duplicate events.

### 5.2 Foreign Keys

Foreign keys should prevent invalid relationships.

Examples:

- `signals.company_id` references `companies.id`.
- `signals.raw_signal_id` references `raw_signals.id`.
- `contacts.company_id` references `companies.id`.
- `raw_signals.ingestion_job_id` references `ingestion_jobs.id`.

### 5.3 Transactions

Each processing batch should use a database transaction.

The transaction should:

1. Persist successfully normalized signals.
2. Update the associated raw signal processing states.
3. Update ingestion job progress.
4. Commit all related changes together.

If the transaction fails, all its database changes should roll back.

### 5.4 Idempotency

Repeated processing of the same source event should not create duplicate normalized signals.

Idempotency must be enforced through stable event identity and database constraints, not only application-level checks.

## 6. Data Provenance

Important company and signal information should retain its origin.

For example, employee count may come from a CRM, an enrichment provider, or a company website.

The system should eventually track:

- Attribute name.
- Attribute value.
- Source.
- Observation timestamp.
- Confidence or verification status.

This allows the system to resolve conflicting information without silently overwriting reliable data.

## 7. Future Database Extensions

The following entities will be introduced as the product expands:

- Enrichment Runs
- ICP Scores
- Contact Verifications
- Research Briefs
- Outreach Sequences
- Outreach Messages
- Approvals
- Activities
- Opportunities
- Integration Events
- Audit Logs
- Dead Letter Queue

These are intentionally excluded from the first database implementation to keep the initial release focused.

## 8. Design Decisions Pending Validation

The following decisions must be finalized before migrations:

1. Company identity resolution and domain uniqueness rules.
2. Raw event retention and duplicate detection policy.
3. Handling of signals with unresolved company identities.
4. Contact deduplication rules.
5. Batch size and checkpoint strategy.
6. Indexing strategy for frequently queried fields.
7. Retention and deletion policies.

## 9. Initial Implementation Scope

The first database implementation will cover:

- Companies
- Ingestion Jobs
- Raw Signals
- Signals
- Contacts

The implementation will use PostgreSQL, SQLAlchemy, and Alembic migrations.

The schema will evolve through version-controlled migrations rather than manual database modifications.

---

**Document status:** Initial design proposal. The schema must be reviewed and refined before production deployment.