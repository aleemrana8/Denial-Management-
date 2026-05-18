-- Healthcare Denial Management Platform
-- SQL Server Database Schema
-- HIPAA Compliant Schema Design

CREATE DATABASE denial_management;
GO
USE denial_management;
GO

-- ============================================
-- Users Table (RBAC)
-- ============================================
CREATE TABLE users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    email NVARCHAR(255) NOT NULL UNIQUE,
    hashed_password NVARCHAR(512) NOT NULL,
    full_name NVARCHAR(255) NOT NULL,
    role NVARCHAR(50) NOT NULL DEFAULT 'viewer',  -- admin, analyst, reviewer, viewer
    is_active BIT DEFAULT 1,
    is_verified BIT DEFAULT 0,
    organization NVARCHAR(255) NULL,
    last_login DATETIME2 NULL,
    created_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 DEFAULT SYSUTCDATETIME()
);

CREATE INDEX ix_users_email ON users(email);
CREATE INDEX ix_users_role ON users(role);
GO

-- ============================================
-- Claims Table (Core Entity)
-- ============================================
CREATE TABLE claims (
    id INT IDENTITY(1,1) PRIMARY KEY,
    claim_id NVARCHAR(50) NOT NULL UNIQUE,
    patient_id NVARCHAR(50) NOT NULL,
    patient_name NVARCHAR(255) NULL,
    patient_dob DATE NULL,
    patient_gender NVARCHAR(10) NULL,

    -- Provider
    provider_npi NVARCHAR(20) NOT NULL,
    provider_name NVARCHAR(255) NULL,
    provider_taxonomy NVARCHAR(20) NULL,
    billing_provider_npi NVARCHAR(20) NULL,
    rendering_provider_npi NVARCHAR(20) NULL,
    facility_code NVARCHAR(10) NULL,

    -- Payer
    payer_id NVARCHAR(50) NOT NULL,
    payer_name NVARCHAR(255) NULL,
    plan_type NVARCHAR(50) NULL,
    subscriber_id NVARCHAR(50) NULL,
    group_number NVARCHAR(50) NULL,

    -- Clinical
    primary_icd10 NVARCHAR(10) NOT NULL,
    secondary_icd10 NVARCHAR(255) NULL,
    cpt_code NVARCHAR(10) NOT NULL,
    cpt_description NVARCHAR(500) NULL,
    modifier_1 NVARCHAR(5) NULL,
    modifier_2 NVARCHAR(5) NULL,
    modifier_3 NVARCHAR(5) NULL,
    modifier_4 NVARCHAR(5) NULL,
    revenue_code NVARCHAR(10) NULL,
    drg_code NVARCHAR(10) NULL,
    place_of_service NVARCHAR(5) NULL,
    type_of_service NVARCHAR(5) NULL,

    -- Authorization
    authorization_number NVARCHAR(50) NULL,
    referral_number NVARCHAR(50) NULL,
    prior_auth_required BIT DEFAULT 0,

    -- Financial
    billed_amount DECIMAL(12,2) NOT NULL,
    allowed_amount DECIMAL(12,2) NULL,
    paid_amount DECIMAL(12,2) NULL,
    copay DECIMAL(12,2) NULL,
    deductible DECIMAL(12,2) NULL,
    coinsurance DECIMAL(12,2) NULL,
    units INT DEFAULT 1,

    -- Dates
    service_date DATE NOT NULL,
    admission_date DATE NULL,
    discharge_date DATE NULL,
    submission_date DATETIME2 NULL,
    adjudication_date DATETIME2 NULL,

    -- Claim Metadata
    claim_type NVARCHAR(20) NULL,
    claim_frequency NVARCHAR(5) NULL,
    filing_indicator NVARCHAR(10) NULL,
    claim_status NVARCHAR(30) DEFAULT 'submitted',

    -- Denial Info
    is_denied BIT DEFAULT 0,
    denial_code NVARCHAR(20) NULL,
    denial_category NVARCHAR(50) NULL,
    denial_reason NVARCHAR(MAX) NULL,
    remark_codes NVARCHAR(255) NULL,

    -- ML Predictions
    predicted_outcome NVARCHAR(20) NULL,
    prediction_confidence FLOAT NULL,
    predicted_denial_category NVARCHAR(50) NULL,
    predicted_denial_code NVARCHAR(20) NULL,
    ptl_risk_score FLOAT NULL,
    ai_recommendation NVARCHAR(MAX) NULL,

    -- Feature Engineering (cached)
    provider_denial_rate FLOAT NULL,
    payer_denial_rate FLOAT NULL,
    cpt_denial_rate FLOAT NULL,
    icd_denial_rate FLOAT NULL,
    historical_claim_count INT NULL,
    days_since_last_claim INT NULL,

    -- Audit
    raw_edi NVARCHAR(MAX) NULL,
    created_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    created_by INT NULL,
    updated_by INT NULL
);

CREATE INDEX ix_claims_claim_id ON claims(claim_id);
CREATE INDEX ix_claims_patient_id ON claims(patient_id);
CREATE INDEX ix_claims_provider_npi ON claims(provider_npi);
CREATE INDEX ix_claims_payer_id ON claims(payer_id);
CREATE INDEX ix_claims_primary_icd10 ON claims(primary_icd10);
CREATE INDEX ix_claims_cpt_code ON claims(cpt_code);
CREATE INDEX ix_claims_claim_status ON claims(claim_status);
CREATE INDEX ix_claims_is_denied ON claims(is_denied);
CREATE INDEX ix_claims_denial_code ON claims(denial_code);
CREATE INDEX ix_claims_service_payer ON claims(service_date, payer_id);
CREATE INDEX ix_claims_status_date ON claims(claim_status, submission_date);
CREATE INDEX ix_claims_denial ON claims(is_denied, denial_code);
CREATE INDEX ix_claims_ptl ON claims(ptl_risk_score) WHERE ptl_risk_score > 0;
GO

-- ============================================
-- Audit Logs (HIPAA Compliance)
-- ============================================
CREATE TABLE audit_logs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NULL,
    user_email NVARCHAR(255) NULL,
    action NVARCHAR(100) NOT NULL,
    resource_type NVARCHAR(100) NOT NULL,
    resource_id NVARCHAR(100) NULL,
    details NVARCHAR(MAX) NULL,  -- JSON
    ip_address NVARCHAR(50) NULL,
    user_agent NVARCHAR(500) NULL,
    status NVARCHAR(20) DEFAULT 'success',
    created_at DATETIME2 DEFAULT SYSUTCDATETIME()
);

CREATE INDEX ix_audit_action ON audit_logs(action);
CREATE INDEX ix_audit_created ON audit_logs(created_at);
CREATE INDEX ix_audit_user ON audit_logs(user_id);
GO

-- ============================================
-- Prediction Logs (Model Audit Trail)
-- ============================================
CREATE TABLE prediction_logs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    claim_id NVARCHAR(50) NOT NULL,
    model_name NVARCHAR(100) NOT NULL,
    model_version NVARCHAR(50) NULL,
    input_features NVARCHAR(MAX) NULL,  -- JSON
    prediction NVARCHAR(100) NOT NULL,
    confidence NVARCHAR(20) NULL,
    latency_ms INT NULL,
    created_at DATETIME2 DEFAULT SYSUTCDATETIME()
);

CREATE INDEX ix_pred_claim ON prediction_logs(claim_id);
CREATE INDEX ix_pred_model ON prediction_logs(model_name);
GO

-- ============================================
-- Model Metrics (Training History)
-- ============================================
CREATE TABLE model_metrics (
    id INT IDENTITY(1,1) PRIMARY KEY,
    model_name NVARCHAR(100) NOT NULL,
    model_version NVARCHAR(50) NOT NULL,
    accuracy NVARCHAR(20) NULL,
    precision_score NVARCHAR(20) NULL,
    recall NVARCHAR(20) NULL,
    f1_score NVARCHAR(20) NULL,
    auc_roc NVARCHAR(20) NULL,
    training_samples INT NULL,
    feature_importance NVARCHAR(MAX) NULL,  -- JSON
    trained_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    is_active NVARCHAR(5) DEFAULT 'true'
);

CREATE INDEX ix_model_name ON model_metrics(model_name);
GO

-- ============================================
-- Useful Views
-- ============================================
CREATE VIEW vw_denial_summary AS
SELECT
    payer_id,
    payer_name,
    COUNT(*) as total_claims,
    SUM(CASE WHEN is_denied = 1 THEN 1 ELSE 0 END) as denied_claims,
    CAST(SUM(CASE WHEN is_denied = 1 THEN 1 ELSE 0 END) AS FLOAT) / NULLIF(COUNT(*), 0) * 100 as denial_rate,
    SUM(billed_amount) as total_billed,
    SUM(CASE WHEN is_denied = 1 THEN billed_amount ELSE 0 END) as denied_amount
FROM claims
GROUP BY payer_id, payer_name;
GO

CREATE VIEW vw_ptl_queue AS
SELECT
    claim_id, patient_id, payer_name, cpt_code, primary_icd10,
    billed_amount, ptl_risk_score, predicted_outcome,
    predicted_denial_category, predicted_denial_code, ai_recommendation
FROM claims
WHERE ptl_risk_score > 25 AND claim_status IN ('submitted', 'pending')
GO

-- ============================================
-- Tenants Table (Multi-Tenant SaaS)
-- ============================================
CREATE TABLE tenants (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    slug NVARCHAR(100) NOT NULL UNIQUE,
    domain NVARCHAR(255) NULL,

    -- Subscription
    plan NVARCHAR(50) DEFAULT 'starter',
    max_users INT DEFAULT 5,
    max_claims_per_month INT DEFAULT 1000,
    features NVARCHAR(MAX) NULL,  -- JSON

    -- Contact
    admin_email NVARCHAR(255) NOT NULL,
    phone NVARCHAR(50) NULL,
    address NVARCHAR(MAX) NULL,

    -- HIPAA
    baa_signed BIT DEFAULT 0,
    baa_signed_date DATETIME2 NULL,
    hipaa_contact NVARCHAR(255) NULL,

    -- Config
    settings NVARCHAR(MAX) NULL,  -- JSON
    npi_numbers NVARCHAR(MAX) NULL,  -- JSON
    payer_ids NVARCHAR(MAX) NULL,  -- JSON

    -- Status
    is_active BIT DEFAULT 1,
    claims_this_month INT DEFAULT 0,
    last_claim_at DATETIME2 NULL,
    created_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 DEFAULT SYSUTCDATETIME()
);

CREATE UNIQUE INDEX ix_tenants_slug ON tenants(slug);
CREATE INDEX ix_tenants_domain ON tenants(domain);
GO

-- ============================================
-- Tenant Usage Tracking
-- ============================================
CREATE TABLE tenant_usage (
    id INT IDENTITY(1,1) PRIMARY KEY,
    tenant_id INT NOT NULL,
    month NVARCHAR(7) NOT NULL,  -- YYYY-MM
    claims_submitted INT DEFAULT 0,
    predictions_made INT DEFAULT 0,
    gpt_calls INT DEFAULT 0,
    api_calls INT DEFAULT 0,
    storage_mb FLOAT DEFAULT 0,
    created_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

CREATE INDEX ix_tenant_usage ON tenant_usage(tenant_id, month);
GO

-- ============================================
-- Workflow Tasks
-- ============================================
CREATE TABLE workflow_tasks (
    id INT IDENTITY(1,1) PRIMARY KEY,
    task_id NVARCHAR(50) NOT NULL UNIQUE,
    claim_id NVARCHAR(50) NOT NULL,
    tenant_id INT NULL,
    action NVARCHAR(50) NOT NULL,
    priority NVARCHAR(20) NOT NULL,
    assigned_to INT NULL,
    assigned_role NVARCHAR(50) DEFAULT 'reviewer',
    reason NVARCHAR(500) NULL,
    sla_deadline DATETIME2 NULL,
    status NVARCHAR(30) DEFAULT 'pending',
    created_at DATETIME2 DEFAULT SYSUTCDATETIME(),
    completed_at DATETIME2 NULL,
    FOREIGN KEY (assigned_to) REFERENCES users(id)
);

CREATE INDEX ix_workflow_status ON workflow_tasks(status);
CREATE INDEX ix_workflow_priority ON workflow_tasks(priority, status);
CREATE INDEX ix_workflow_claim ON workflow_tasks(claim_id);
CREATE INDEX ix_workflow_assigned ON workflow_tasks(assigned_role, status);
GO

-- Add tenant_id to users table
ALTER TABLE users ADD tenant_id INT NULL;
CREATE INDEX ix_users_tenant ON users(tenant_id);
GO

-- Add tenant_id to claims table
ALTER TABLE claims ADD tenant_id INT NULL;
CREATE INDEX ix_claims_tenant ON claims(tenant_id);
GO
