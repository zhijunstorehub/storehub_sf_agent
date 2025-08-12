-- Multi-Platform Metadata Explorer Database Schema
-- Supports Salesforce, Intercom, Chargebee, Redshift, BigQuery, Metabase, NetSuite, and more
-- Designed for scalability, extensibility, and cross-platform relationships

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Create enum types for better data integrity
CREATE TYPE platform_type AS ENUM (
    'salesforce', 'intercom', 'chargebee', 'redshift', 'bigquery', 
    'metabase', 'netsuite', 'userflow', 'mixpanel', 'meta_ads', 
    'google_ads', 'microsoft_ads', 'tiktok_ads', 'storehub', 'talkhub'
);

CREATE TYPE metadata_category AS ENUM (
    'core_business', 'automation', 'user_experience', 'security', 
    'analytics', 'integration', 'data_warehouse', 'marketing', 
    'finance', 'customer_support'
);

CREATE TYPE metadata_type AS ENUM (
    -- Salesforce metadata types
    'custom_object', 'flow', 'validation_rule', 'apex_class', 'apex_trigger', 
    'layout', 'profile', 'permission_set', 'report', 'dashboard', 
    'record_type', 'list_view', 'custom_application', 'sharing_rule',
    'connected_app', 'external_data_source', 'lightning_component',
    'aura_component', 'duplicate_rule', 'workflow_rule', 'process_builder',
    
    -- Data warehouse metadata types
    'table', 'view', 'schema', 'query', 'stored_procedure', 'function',
    'materialized_view', 'index', 'constraint', 'partition',
    
    -- Marketing platform metadata types
    'campaign', 'ad_set', 'ad', 'audience', 'conversion_event', 'pixel',
    'creative', 'landing_page', 'email_template', 'automation_sequence',
    
    -- Customer support metadata types
    'ticket_type', 'workflow', 'macro', 'knowledge_base', 'contact_property',
    'company_property', 'conversation_tag', 'team', 'inbox',
    
    -- Finance/Billing metadata types
    'subscription_plan', 'pricing_table', 'coupon', 'invoice_template',
    'payment_method', 'billing_address', 'tax_rate', 'revenue_metric',
    
    -- Analytics metadata types
    'metric', 'dimension', 'dashboard_component', 'chart', 'filter',
    'calculated_field', 'data_source', 'user_segment', 'funnel', 'cohort',
    
    -- Generic metadata types
    'api_endpoint', 'webhook', 'integration', 'custom_field', 'form',
    'template', 'configuration', 'rule', 'trigger', 'action'
);

CREATE TYPE analysis_status AS ENUM ('pending', 'in_progress', 'completed', 'failed', 'needs_review');
CREATE TYPE field_source AS ENUM ('api', 'ai_generated', 'manual', 'documentation', 'inference');

-- Organizations table (multi-tenancy)
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    domain TEXT,
    
    -- Platform-specific org identifiers
    salesforce_org_id TEXT,
    intercom_workspace_id TEXT,
    chargebee_site_name TEXT,
    bigquery_project_id TEXT,
    redshift_cluster_id TEXT,
    metabase_instance_url TEXT,
    netsuite_account_id TEXT,
    
    -- Organization settings
    timezone TEXT DEFAULT 'UTC',
    currency TEXT DEFAULT 'USD',
    is_sandbox BOOLEAN DEFAULT false,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Platforms table (defines available platforms and their configurations)
CREATE TABLE platforms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    platform_type platform_type NOT NULL,
    platform_name TEXT NOT NULL, -- Display name
    
    -- Connection configuration
    connection_config JSONB, -- API keys, endpoints, auth tokens, etc.
    is_active BOOLEAN DEFAULT true,
    is_connected BOOLEAN DEFAULT false,
    
    -- Platform-specific settings
    api_version TEXT,
    sync_frequency INTERVAL DEFAULT '1 hour',
    last_sync_at TIMESTAMP WITH TIME ZONE,
    next_sync_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata extraction settings
    enabled_metadata_types metadata_type[],
    extraction_priority INTEGER DEFAULT 5, -- 1 = highest, 5 = lowest
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(organization_id, platform_type)
);

-- Universal metadata objects table (replaces salesforce_objects)
CREATE TABLE metadata_objects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    platform_id UUID REFERENCES platforms(id) ON DELETE CASCADE,
    
    -- Object identification
    object_name TEXT NOT NULL,
    object_label TEXT,
    object_type metadata_type NOT NULL,
    category metadata_category,
    
    -- Platform-specific identifier
    platform_object_id TEXT, -- e.g., Salesforce object API name, BigQuery table ID
    parent_object_id UUID REFERENCES metadata_objects(id), -- For hierarchical relationships
    
    -- Object properties
    is_custom BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true,
    description TEXT,
    
    -- Platform-specific metadata
    platform_metadata JSONB, -- Raw metadata from platform API
    
    -- Analytics and usage
    record_count BIGINT,
    usage_frequency INTEGER DEFAULT 0, -- How often accessed/queried
    business_impact_score DECIMAL(3,1), -- 1-10 business importance
    
    -- Access control
    is_queryable BOOLEAN DEFAULT true,
    is_searchable BOOLEAN DEFAULT true,
    is_public BOOLEAN DEFAULT false,
    
    -- Audit and sync
    last_analyzed_at TIMESTAMP WITH TIME ZONE,
    last_synced_at TIMESTAMP WITH TIME ZONE,
    sync_status analysis_status DEFAULT 'pending',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(organization_id, platform_id, object_name, object_type)
);

-- Universal metadata fields/properties table (replaces salesforce_fields)
CREATE TABLE metadata_fields (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    platform_id UUID REFERENCES platforms(id) ON DELETE CASCADE,
    object_id UUID REFERENCES metadata_objects(id) ON DELETE CASCADE,
    
    -- Field identification
    field_name TEXT NOT NULL,
    field_label TEXT,
    field_path TEXT, -- For nested fields (e.g., JSON paths, object.property)
    
    -- Field properties
    field_type TEXT, -- Platform-specific type
    data_type TEXT, -- Normalized type (string, number, boolean, date, etc.)
    is_custom BOOLEAN DEFAULT false,
    is_required BOOLEAN DEFAULT false,
    is_unique BOOLEAN DEFAULT false,
    is_encrypted BOOLEAN DEFAULT false,
    
    -- Descriptions and AI analysis
    description TEXT,
    ai_description TEXT,
    business_purpose TEXT, -- Business context and usage
    source field_source DEFAULT 'api',
    confidence_score DECIMAL(3,1) CHECK (confidence_score >= 0 AND confidence_score <= 10),
    needs_review BOOLEAN DEFAULT false,
    analysis_status analysis_status DEFAULT 'pending',
    
    -- Field constraints and validation
    field_length INTEGER,
    min_value DECIMAL,
    max_value DECIMAL,
    precision_digits INTEGER,
    scale_digits INTEGER,
    default_value TEXT,
    allowed_values JSONB, -- For enums, picklists, etc.
    validation_rules JSONB,
    
    -- Relationships and references
    relationship_type TEXT, -- 'lookup', 'master_detail', 'foreign_key', etc.
    reference_to_object_id UUID REFERENCES metadata_objects(id),
    reference_to_field_id UUID REFERENCES metadata_fields(id),
    cascade_delete BOOLEAN DEFAULT false,
    
    -- Platform-specific metadata
    platform_metadata JSONB,
    
    -- Usage analytics
    query_frequency INTEGER DEFAULT 0,
    filter_frequency INTEGER DEFAULT 0,
    business_criticality INTEGER DEFAULT 3, -- 1-5 scale
    
    -- Semantic search
    description_vector vector(1536), -- OpenAI embedding dimension
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_analyzed_at TIMESTAMP WITH TIME ZONE,
    
    UNIQUE(organization_id, platform_id, object_id, field_name)
);

-- Cross-platform relationships table
CREATE TABLE cross_platform_relationships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    
    -- Source and target can be objects or fields
    source_object_id UUID REFERENCES metadata_objects(id),
    source_field_id UUID REFERENCES metadata_fields(id),
    target_object_id UUID REFERENCES metadata_objects(id),
    target_field_id UUID REFERENCES metadata_fields(id),
    
    -- Relationship properties
    relationship_type TEXT NOT NULL, -- 'sync', 'mapping', 'integration', 'dependency'
    relationship_strength DECIMAL(3,2) DEFAULT 0.5, -- 0-1 confidence of relationship
    
    -- Business context
    business_purpose TEXT,
    sync_direction TEXT, -- 'one_way', 'bidirectional', 'source_to_target', 'target_to_source'
    
    -- Integration details
    integration_method TEXT, -- 'api', 'webhook', 'etl', 'manual'
    sync_frequency INTERVAL,
    last_sync_at TIMESTAMP WITH TIME ZONE,
    
    -- Discovery method
    discovered_by TEXT DEFAULT 'manual', -- 'manual', 'ai_inference', 'data_lineage', 'api_analysis'
    discovery_confidence DECIMAL(3,2),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Enhanced field history with platform awareness
CREATE TABLE metadata_field_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    field_id UUID REFERENCES metadata_fields(id) ON DELETE CASCADE,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    platform_id UUID REFERENCES platforms(id) ON DELETE CASCADE,
    
    -- Change tracking
    change_type TEXT NOT NULL, -- 'description', 'ai_description', 'business_purpose', 'metadata'
    
    -- Old and new values
    old_value TEXT,
    new_value TEXT,
    old_metadata JSONB,
    new_metadata JSONB,
    
    -- Change context
    changed_by TEXT DEFAULT 'system',
    change_reason TEXT,
    user_feedback TEXT,
    version_number INTEGER DEFAULT 1,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Universal analysis jobs
CREATE TABLE analysis_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    platform_id UUID REFERENCES platforms(id),
    
    -- Job details
    job_type TEXT NOT NULL, -- 'metadata_extraction', 'ai_analysis', 'relationship_discovery'
    job_category metadata_category,
    status analysis_status DEFAULT 'pending',
    priority INTEGER DEFAULT 3, -- 1-5 priority level
    
    -- Job configuration
    config JSONB,
    target_objects UUID[],
    target_metadata_types metadata_type[],
    
    -- Progress tracking
    total_items INTEGER DEFAULT 0,
    processed_items INTEGER DEFAULT 0,
    failed_items INTEGER DEFAULT 0,
    success_rate DECIMAL(5,2),
    
    -- Results and errors
    results JSONB,
    error_message TEXT,
    warnings JSONB,
    
    -- Performance metrics
    processing_time_ms INTEGER,
    memory_usage_mb INTEGER,
    api_calls_made INTEGER,
    
    -- Timing
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    estimated_completion_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Business glossary and data dictionary
CREATE TABLE business_glossary (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    
    -- Term definition
    term TEXT NOT NULL,
    definition TEXT NOT NULL,
    business_context TEXT,
    usage_examples TEXT[],
    
    -- Categorization
    category metadata_category,
    domain TEXT, -- 'sales', 'marketing', 'finance', 'operations'
    tags TEXT[],
    
    -- Relationships to metadata
    related_objects UUID[],
    related_fields UUID[],
    
    -- Governance
    owner_name TEXT,
    owner_email TEXT,
    approval_status TEXT DEFAULT 'draft', -- 'draft', 'approved', 'deprecated'
    approved_by TEXT,
    approved_at TIMESTAMP WITH TIME ZONE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(organization_id, term)
);

-- Performance indexes
CREATE INDEX idx_metadata_objects_platform ON metadata_objects(organization_id, platform_id, object_type);
CREATE INDEX idx_metadata_objects_category ON metadata_objects(organization_id, category);
CREATE INDEX idx_metadata_objects_name ON metadata_objects(organization_id, object_name);

CREATE INDEX idx_metadata_fields_object ON metadata_fields(organization_id, object_id);
CREATE INDEX idx_metadata_fields_platform ON metadata_fields(organization_id, platform_id);
CREATE INDEX idx_metadata_fields_type ON metadata_fields(organization_id, data_type);
CREATE INDEX idx_metadata_fields_needs_review ON metadata_fields(organization_id, needs_review) WHERE needs_review = true;
CREATE INDEX idx_metadata_fields_confidence ON metadata_fields(organization_id, confidence_score);

-- Full-text search indexes
CREATE INDEX idx_metadata_objects_search ON metadata_objects USING gin(to_tsvector('english', 
    COALESCE(object_name, '') || ' ' || COALESCE(object_label, '') || ' ' || COALESCE(description, '')));
    
CREATE INDEX idx_metadata_fields_search ON metadata_fields USING gin(to_tsvector('english', 
    COALESCE(field_name, '') || ' ' || COALESCE(field_label, '') || ' ' || 
    COALESCE(description, '') || ' ' || COALESCE(ai_description, '')));

-- Vector similarity search
CREATE INDEX idx_metadata_fields_vector ON metadata_fields USING ivfflat (description_vector vector_cosine_ops) WITH (lists = 100);

-- Cross-platform relationship indexes
CREATE INDEX idx_cross_platform_rel_source ON cross_platform_relationships(organization_id, source_object_id, source_field_id);
CREATE INDEX idx_cross_platform_rel_target ON cross_platform_relationships(organization_id, target_object_id, target_field_id);
CREATE INDEX idx_cross_platform_rel_type ON cross_platform_relationships(organization_id, relationship_type);

-- RLS (Row Level Security) for multi-tenancy
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE platforms ENABLE ROW LEVEL SECURITY;
ALTER TABLE metadata_objects ENABLE ROW LEVEL SECURITY;
ALTER TABLE metadata_fields ENABLE ROW LEVEL SECURITY;
ALTER TABLE cross_platform_relationships ENABLE ROW LEVEL SECURITY;
ALTER TABLE metadata_field_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE business_glossary ENABLE ROW LEVEL SECURITY;

-- Auto-update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_organizations_updated_at BEFORE UPDATE ON organizations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_platforms_updated_at BEFORE UPDATE ON platforms
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_metadata_objects_updated_at BEFORE UPDATE ON metadata_objects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_metadata_fields_updated_at BEFORE UPDATE ON metadata_fields
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_business_glossary_updated_at BEFORE UPDATE ON business_glossary
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Views for common queries
CREATE VIEW v_platform_summary AS
SELECT 
    o.name as org_name,
    p.platform_type,
    p.platform_name,
    p.is_connected,
    COUNT(DISTINCT mo.id) as total_objects,
    COUNT(DISTINCT mf.id) as total_fields,
    p.last_sync_at,
    p.next_sync_at
FROM organizations o
JOIN platforms p ON o.id = p.organization_id
LEFT JOIN metadata_objects mo ON p.id = mo.platform_id
LEFT JOIN metadata_fields mf ON mo.id = mf.object_id
GROUP BY o.id, o.name, p.id, p.platform_type, p.platform_name, p.is_connected, p.last_sync_at, p.next_sync_at;

CREATE VIEW v_cross_platform_data_lineage AS
SELECT 
    cpr.id,
    cpr.relationship_type,
    cpr.business_purpose,
    
    -- Source platform and object info
    sp.platform_type as source_platform,
    smo.object_name as source_object,
    smf.field_name as source_field,
    
    -- Target platform and object info
    tp.platform_type as target_platform,
    tmo.object_name as target_object,
    tmf.field_name as target_field,
    
    cpr.relationship_strength,
    cpr.sync_direction,
    cpr.last_sync_at
FROM cross_platform_relationships cpr
LEFT JOIN metadata_objects smo ON cpr.source_object_id = smo.id
LEFT JOIN metadata_fields smf ON cpr.source_field_id = smf.id
LEFT JOIN platforms sp ON smo.platform_id = sp.id
LEFT JOIN metadata_objects tmo ON cpr.target_object_id = tmo.id
LEFT JOIN metadata_fields tmf ON cpr.target_field_id = tmf.id
LEFT JOIN platforms tp ON tmo.platform_id = tp.id;

-- Sample data insertion function
CREATE OR REPLACE FUNCTION insert_sample_multi_platform_data(org_id UUID)
RETURNS VOID AS $$
BEGIN
    -- Insert sample platforms
    INSERT INTO platforms (organization_id, platform_type, platform_name, is_connected, enabled_metadata_types) VALUES
    (org_id, 'salesforce', 'Salesforce Production', true, ARRAY['custom_object', 'flow', 'validation_rule', 'apex_class']::metadata_type[]),
    (org_id, 'chargebee', 'ChargeBee Billing', true, ARRAY['subscription_plan', 'pricing_table', 'coupon']::metadata_type[]),
    (org_id, 'bigquery', 'BigQuery Data Warehouse', true, ARRAY['table', 'view', 'query']::metadata_type[]),
    (org_id, 'intercom', 'Intercom Support', true, ARRAY['contact_property', 'workflow', 'knowledge_base']::metadata_type[]);
END;
$$ LANGUAGE plpgsql;

-- Migration helper function to convert existing Salesforce data
CREATE OR REPLACE FUNCTION migrate_salesforce_data_to_multiplatform(org_id UUID)
RETURNS TEXT AS $$
DECLARE
    salesforce_platform_id UUID;
    object_count INTEGER := 0;
    field_count INTEGER := 0;
BEGIN
    -- Create Salesforce platform record
    INSERT INTO platforms (organization_id, platform_type, platform_name, is_connected)
    VALUES (org_id, 'salesforce', 'Salesforce', true)
    RETURNING id INTO salesforce_platform_id;
    
    -- Migrate salesforce_objects to metadata_objects
    INSERT INTO metadata_objects (
        organization_id, platform_id, object_name, object_label, object_type,
        is_custom, description, platform_metadata, record_count, last_analyzed_at,
        created_at, updated_at
    )
    SELECT 
        so.organization_id,
        salesforce_platform_id,
        so.object_name,
        so.object_label,
        'custom_object'::metadata_type,
        so.is_custom,
        so.description,
        so.raw_metadata,
        so.record_count,
        so.last_analyzed_at,
        so.created_at,
        so.updated_at
    FROM salesforce_objects so
    WHERE so.organization_id = org_id;
    
    GET DIAGNOSTICS object_count = ROW_COUNT;
    
    -- Migrate salesforce_fields to metadata_fields
    INSERT INTO metadata_fields (
        organization_id, platform_id, object_id, field_name, field_label,
        field_type, data_type, is_custom, description, ai_description,
        confidence_score, needs_review, analysis_status, field_length,
        precision_digits, scale_digits, default_value, platform_metadata,
        created_at, updated_at, last_analyzed_at
    )
    SELECT 
        sf.organization_id,
        salesforce_platform_id,
        mo.id as object_id,
        sf.field_name,
        sf.field_label,
        sf.field_type,
        sf.data_type,
        sf.is_custom,
        sf.description,
        sf.ai_description,
        sf.confidence_score,
        sf.needs_review,
        sf.analysis_status,
        sf.field_length,
        sf.precision_digits,
        sf.scale_digits,
        sf.default_value,
        sf.raw_metadata,
        sf.created_at,
        sf.updated_at,
        sf.last_analyzed_at
    FROM salesforce_fields sf
    JOIN metadata_objects mo ON (mo.object_name = sf.object_name AND mo.platform_id = salesforce_platform_id)
    WHERE sf.organization_id = org_id;
    
    GET DIAGNOSTICS field_count = ROW_COUNT;
    
    RETURN format('Migration completed: %s objects, %s fields migrated', object_count, field_count);
END;
$$ LANGUAGE plpgsql;

