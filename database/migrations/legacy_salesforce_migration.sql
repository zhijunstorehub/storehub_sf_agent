-- SALESFORCE SCHEMA MIGRATION PLAN
-- Renames existing tables with salesforce_ prefix and adds new Salesforce metadata tables
-- 100% SAFE: Creates new tables, migrates data, keeps originals as backup

-- =============================================================================
-- STEP 0: FIX ORGANIZATIONS TABLE STRUCTURE (Required for foreign keys)
-- =============================================================================
-- Note: Addresses Supabase assistant recommendations:
-- 1. ✅ Creates proper UUID primary key with gen_random_uuid()
-- 2. ✅ Preserves original ID in original_id field 
-- 3. ✅ Ensures data integrity with ON CONFLICT handling
-- 4. ✅ Maintains flexibility for additional Salesforce metadata

-- Create salesforce_organizations with proper UUID primary key structure
CREATE TABLE IF NOT EXISTS salesforce_organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    original_id UUID,  -- To preserve original ID if needed
    name VARCHAR(255),
    salesforce_org_id VARCHAR(50),
    domain VARCHAR(255),
    api_version VARCHAR(10),
    is_sandbox BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Optional: Add unique constraint on original ID if needed
    UNIQUE(original_id)
);

-- Migrate data from existing organizations table  
INSERT INTO salesforce_organizations (
    original_id, 
    name, 
    salesforce_org_id,
    domain,
    api_version,
    is_sandbox,
    created_at,
    updated_at
)
SELECT 
    id::UUID as original_id,  -- Preserve original ID as reference
    name, 
    salesforce_org_id,
    domain,
    api_version,
    is_sandbox,
    created_at::TIMESTAMPTZ,
    updated_at::TIMESTAMPTZ
FROM organizations
ON CONFLICT (original_id) DO NOTHING;

-- =============================================================================
-- STEP 1: RENAME OTHER EXISTING TABLES WITH SALESFORCE PREFIX
-- =============================================================================

-- Rename field_history → salesforce_field_history
CREATE TABLE IF NOT EXISTS salesforce_field_history AS 
SELECT * FROM field_history;

-- Rename field_summary → salesforce_field_summary  
CREATE TABLE IF NOT EXISTS salesforce_field_summary AS
SELECT * FROM field_summary;

-- Rename field_annotations → salesforce_field_annotations
CREATE TABLE IF NOT EXISTS salesforce_field_annotations AS
SELECT * FROM field_annotations;

-- =============================================================================
-- STEP 2: CREATE NEW SALESFORCE METADATA TABLES
-- =============================================================================

-- Salesforce Flows Table
CREATE TABLE IF NOT EXISTS salesforce_flows (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    display_name VARCHAR(255),
    salesforce_id VARCHAR(50),
    
    -- Flow-specific fields
    status VARCHAR(50), -- Active, Inactive, Draft
    flow_type VARCHAR(100), -- Screen Flow, Record-Triggered Flow, etc.
    trigger_type VARCHAR(100), -- AfterInsert, AfterUpdate, etc.
    triggering_object VARCHAR(255),
    trigger_condition TEXT,
    
    -- Process details
    process_type VARCHAR(100), -- Workflow, Flow, Process Builder
    description TEXT,
    version_number INTEGER,
    is_active BOOLEAN DEFAULT false,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Package info
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Raw metadata and XML
    flow_xml TEXT, -- Full flow XML
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- Salesforce Validation Rules Table
CREATE TABLE IF NOT EXISTS salesforce_validation_rules (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    display_name VARCHAR(255),
    salesforce_id VARCHAR(50),
    
    -- Validation rule specific
    object_name VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    validation_formula TEXT,
    error_message TEXT,
    error_display_field VARCHAR(255),
    
    -- Details
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Package info
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, object_name, full_name)
);

-- Salesforce Apex Classes Table
CREATE TABLE IF NOT EXISTS salesforce_apex_classes (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    salesforce_id VARCHAR(50),
    
    -- Apex class specific
    class_name VARCHAR(255) NOT NULL,
    api_version DECIMAL(3,1),
    status VARCHAR(50), -- Active, Inactive
    
    -- Code details
    body_crc INTEGER,
    length_without_comments INTEGER,
    
    -- Details
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Package info
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- Salesforce Apex Triggers Table
CREATE TABLE IF NOT EXISTS salesforce_apex_triggers (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    salesforce_id VARCHAR(50),
    
    -- Trigger specific
    trigger_name VARCHAR(255) NOT NULL,
    table_enum_or_id VARCHAR(255), -- The SObject this trigger is on
    api_version DECIMAL(3,1),
    status VARCHAR(50), -- Active, Inactive
    
    -- Trigger events
    usage_before_insert BOOLEAN DEFAULT false,
    usage_after_insert BOOLEAN DEFAULT false,
    usage_before_update BOOLEAN DEFAULT false,
    usage_after_update BOOLEAN DEFAULT false,
    usage_before_delete BOOLEAN DEFAULT false,
    usage_after_delete BOOLEAN DEFAULT false,
    usage_after_undelete BOOLEAN DEFAULT false,
    
    -- Code details
    body_crc INTEGER,
    length_without_comments INTEGER,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Package info
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- Salesforce Profiles Table
CREATE TABLE IF NOT EXISTS salesforce_profiles (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    salesforce_id VARCHAR(50),
    
    -- Profile specific
    profile_name VARCHAR(255) NOT NULL,
    user_type VARCHAR(100), -- Standard, PowerPartner, etc.
    
    -- License info
    user_license VARCHAR(255),
    
    -- Details
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- Salesforce Reports Table
CREATE TABLE IF NOT EXISTS salesforce_reports (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    salesforce_id VARCHAR(50),
    
    -- Report specific
    report_name VARCHAR(255) NOT NULL,
    report_type VARCHAR(255),
    format VARCHAR(100), -- Tabular, Summary, Matrix
    
    -- Folder and sharing
    folder_name VARCHAR(255),
    
    -- Details
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- Salesforce Dashboards Table
CREATE TABLE IF NOT EXISTS salesforce_dashboards (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    organization_id UUID REFERENCES salesforce_organizations(id) ON DELETE CASCADE,
    
    -- Core identification
    full_name VARCHAR(255) NOT NULL,
    salesforce_id VARCHAR(50),
    
    -- Dashboard specific
    dashboard_name VARCHAR(255) NOT NULL,
    
    -- Folder and sharing
    folder_name VARCHAR(255),
    running_user_id VARCHAR(50),
    
    -- Layout
    background_end_color VARCHAR(10),
    background_fade_direction VARCHAR(50),
    background_start_color VARCHAR(10),
    
    -- Details
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Raw metadata
    raw_metadata JSONB,
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(organization_id, full_name)
);

-- =============================================================================
-- STEP 3: CREATE INDEXES FOR PERFORMANCE
-- =============================================================================

-- Salesforce Flows indexes
CREATE INDEX IF NOT EXISTS idx_sf_flows_org_status ON salesforce_flows(organization_id, status);
CREATE INDEX IF NOT EXISTS idx_sf_flows_object ON salesforce_flows(triggering_object);
CREATE INDEX IF NOT EXISTS idx_sf_flows_type ON salesforce_flows(flow_type);
CREATE INDEX IF NOT EXISTS idx_sf_flows_modified ON salesforce_flows(last_modified_date);

-- Salesforce Validation Rules indexes
CREATE INDEX IF NOT EXISTS idx_sf_validation_org_object ON salesforce_validation_rules(organization_id, object_name);
CREATE INDEX IF NOT EXISTS idx_sf_validation_active ON salesforce_validation_rules(is_active);

-- Salesforce Apex Classes indexes
CREATE INDEX IF NOT EXISTS idx_sf_apex_classes_org_status ON salesforce_apex_classes(organization_id, status);
CREATE INDEX IF NOT EXISTS idx_sf_apex_classes_modified ON salesforce_apex_classes(last_modified_date);

-- Salesforce Apex Triggers indexes
CREATE INDEX IF NOT EXISTS idx_sf_apex_triggers_org_table ON salesforce_apex_triggers(organization_id, table_enum_or_id);
CREATE INDEX IF NOT EXISTS idx_sf_apex_triggers_events ON salesforce_apex_triggers(usage_before_insert, usage_after_insert, usage_before_update, usage_after_update);

-- Salesforce Profiles indexes
CREATE INDEX IF NOT EXISTS idx_sf_profiles_org_type ON salesforce_profiles(organization_id, user_type);

-- Salesforce Reports indexes
CREATE INDEX IF NOT EXISTS idx_sf_reports_org_type ON salesforce_reports(organization_id, report_type);
CREATE INDEX IF NOT EXISTS idx_sf_reports_folder ON salesforce_reports(folder_name);

-- Salesforce Dashboards indexes
CREATE INDEX IF NOT EXISTS idx_sf_dashboards_org ON salesforce_dashboards(organization_id);
CREATE INDEX IF NOT EXISTS idx_sf_dashboards_folder ON salesforce_dashboards(folder_name);

-- =============================================================================
-- STEP 4: CREATE SUMMARY VIEWS
-- =============================================================================

-- Comprehensive Salesforce metadata summary
CREATE OR REPLACE VIEW salesforce_metadata_summary AS
SELECT 
    'Objects' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE is_custom = true) as custom_count,
    MAX(updated_at) as last_extracted
FROM salesforce_objects
UNION ALL
SELECT 
    'Fields' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE is_custom = true) as custom_count,
    MAX(updated_at) as last_extracted
FROM salesforce_fields
UNION ALL
SELECT 
    'Flows' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE is_active = true) as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_flows
UNION ALL
SELECT 
    'Validation Rules' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE is_active = true) as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_validation_rules
UNION ALL
SELECT 
    'Apex Classes' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE status = 'Active') as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_apex_classes
UNION ALL
SELECT 
    'Apex Triggers' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) FILTER (WHERE status = 'Active') as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_apex_triggers
UNION ALL
SELECT 
    'Profiles' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_profiles
UNION ALL
SELECT 
    'Reports' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_reports
UNION ALL
SELECT 
    'Dashboards' as metadata_type,
    COUNT(*) as total_count,
    COUNT(*) as active_count,
    MAX(extracted_at) as last_extracted
FROM salesforce_dashboards;

-- =============================================================================
-- STEP 5: ADD COMMENTS FOR DOCUMENTATION
-- =============================================================================

COMMENT ON TABLE salesforce_field_history IS 'History of field changes - migrated from field_history';
COMMENT ON TABLE salesforce_field_summary IS 'Field summary statistics - migrated from field_summary';
COMMENT ON TABLE salesforce_field_annotations IS 'Field annotations - migrated from field_annotations';
COMMENT ON TABLE salesforce_organizations IS 'Salesforce organizations - migrated from organizations';

COMMENT ON TABLE salesforce_flows IS 'Salesforce automation flows and processes';
COMMENT ON TABLE salesforce_validation_rules IS 'Salesforce validation rules by object';
COMMENT ON TABLE salesforce_apex_classes IS 'Salesforce Apex classes';
COMMENT ON TABLE salesforce_apex_triggers IS 'Salesforce Apex triggers';
COMMENT ON TABLE salesforce_profiles IS 'Salesforce user profiles';
COMMENT ON TABLE salesforce_reports IS 'Salesforce reports';
COMMENT ON TABLE salesforce_dashboards IS 'Salesforce dashboards';

COMMENT ON VIEW salesforce_metadata_summary IS 'Summary of all Salesforce metadata types';

-- =============================================================================
-- VERIFICATION QUERIES (Run after migration)
-- =============================================================================

-- Check migration success
-- SELECT 'field_history migrated:', COUNT(*) FROM salesforce_field_history;
-- SELECT 'field_summary migrated:', COUNT(*) FROM salesforce_field_summary;
-- SELECT 'organizations migrated:', COUNT(*) FROM salesforce_organizations;

-- Check new tables are ready
-- SELECT 'flows table created:', COUNT(*) FROM salesforce_flows;
-- SELECT 'validation_rules table created:', COUNT(*) FROM salesforce_validation_rules;
-- SELECT 'apex_classes table created:', COUNT(*) FROM salesforce_apex_classes;

-- View comprehensive summary
-- SELECT * FROM salesforce_metadata_summary;
