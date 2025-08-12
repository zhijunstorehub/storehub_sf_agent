-- Comprehensive Salesforce Metadata Database Schema
-- Based on official Salesforce Metadata API documentation
-- Each metadata type gets its own properly structured tables

-- Core metadata tracking table
CREATE TABLE IF NOT EXISTS metadata_extraction_log (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    extraction_date TIMESTAMPTZ DEFAULT NOW(),
    org_id VARCHAR(50) NOT NULL,
    metadata_type VARCHAR(100) NOT NULL,
    total_extracted INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'completed', -- completed, failed, partial
    extraction_summary JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- CUSTOM OBJECTS & FIELDS (Core Business Data)
-- =============================================================================

CREATE TABLE IF NOT EXISTS custom_objects (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    object_api_name VARCHAR(255) NOT NULL,
    object_label VARCHAR(255),
    plural_label VARCHAR(255),
    description TEXT,
    
    -- Object characteristics
    deployable BOOLEAN DEFAULT true,
    deprecated BOOLEAN DEFAULT false,
    custom BOOLEAN DEFAULT true,
    
    -- Sharing and access
    sharing_model VARCHAR(50), -- Public, Private, ReadWrite, etc.
    external_sharing_model VARCHAR(50),
    
    -- Features
    enable_activities BOOLEAN DEFAULT false,
    enable_bulk_api BOOLEAN DEFAULT true,
    enable_change_data_capture BOOLEAN DEFAULT false,
    enable_feeds BOOLEAN DEFAULT false,
    enable_history BOOLEAN DEFAULT false,
    enable_reports BOOLEAN DEFAULT true,
    enable_search BOOLEAN DEFAULT true,
    enable_streaming_api BOOLEAN DEFAULT true,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, object_api_name)
);

CREATE TABLE IF NOT EXISTS custom_fields (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    object_api_name VARCHAR(255) NOT NULL,
    field_api_name VARCHAR(255) NOT NULL,
    field_label VARCHAR(255),
    description TEXT,
    help_text TEXT,
    
    -- Field type and constraints
    data_type VARCHAR(50) NOT NULL, -- Text, Number, Date, Lookup, etc.
    length INTEGER,
    precision_val INTEGER,
    scale_val INTEGER,
    
    -- Field properties
    required BOOLEAN DEFAULT false,
    unique_field BOOLEAN DEFAULT false,
    external_id BOOLEAN DEFAULT false,
    case_sensitive BOOLEAN DEFAULT false,
    
    -- Relationship fields
    reference_to VARCHAR(255), -- For lookup/master-detail
    relationship_name VARCHAR(255),
    delete_constraint VARCHAR(50), -- SetNull, Restrict, Cascade
    
    -- Picklist fields
    picklist_values JSONB, -- Array of {value, label, active}
    restricted_picklist BOOLEAN DEFAULT false,
    
    -- Formula fields
    formula TEXT,
    formula_return_type VARCHAR(50),
    
    -- Default values
    default_value TEXT,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, object_api_name, field_api_name),
    FOREIGN KEY (org_id, object_api_name) REFERENCES custom_objects(org_id, object_api_name)
);

-- =============================================================================
-- FLOWS (Process Automation)
-- =============================================================================

CREATE TABLE IF NOT EXISTS flows (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    flow_api_name VARCHAR(255) NOT NULL,
    flow_label VARCHAR(255),
    description TEXT,
    
    -- Flow type and configuration
    process_type VARCHAR(50), -- Flow, Workflow, AutoLaunchedFlow, etc.
    trigger_type VARCHAR(50), -- None, RecordAfterSave, RecordBeforeSave, etc.
    triggering_object VARCHAR(255),
    record_trigger_type VARCHAR(50), -- Create, Update, CreateAndUpdate
    
    -- Flow status and versions
    status VARCHAR(20), -- Active, Draft, Obsolete, InvalidDraft
    active_version_number INTEGER,
    api_version DECIMAL(3,1),
    
    -- Template and packaging
    is_template BOOLEAN DEFAULT false,
    manageable_state VARCHAR(50), -- unmanaged, managed, installed
    namespace_prefix VARCHAR(50),
    
    -- Builder information
    builder VARCHAR(50), -- Flow Builder, Process Builder, etc.
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    flow_definition_xml TEXT, -- Complete flow XML
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, flow_api_name)
);

CREATE TABLE IF NOT EXISTS flow_versions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    flow_api_name VARCHAR(255) NOT NULL,
    version_number INTEGER NOT NULL,
    status VARCHAR(20), -- Active, Draft, Obsolete
    description TEXT,
    
    flow_definition_xml TEXT,
    
    created_by_id VARCHAR(50),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_date TIMESTAMPTZ,
    
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, flow_api_name, version_number),
    FOREIGN KEY (org_id, flow_api_name) REFERENCES flows(org_id, flow_api_name)
);

-- =============================================================================
-- VALIDATION RULES (Data Quality)
-- =============================================================================

CREATE TABLE IF NOT EXISTS validation_rules (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    object_api_name VARCHAR(255) NOT NULL,
    rule_api_name VARCHAR(255) NOT NULL,
    rule_label VARCHAR(255),
    description TEXT,
    
    -- Rule logic
    error_condition_formula TEXT NOT NULL,
    error_message TEXT NOT NULL,
    error_display_field VARCHAR(255),
    
    -- Rule status
    active BOOLEAN DEFAULT true,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, object_api_name, rule_api_name)
);

-- =============================================================================
-- APEX CLASSES & TRIGGERS (Custom Code)
-- =============================================================================

CREATE TABLE IF NOT EXISTS apex_classes (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    class_name VARCHAR(255) NOT NULL,
    
    -- Class properties
    status VARCHAR(20), -- Active, Deleted, Inactive
    api_version DECIMAL(3,1),
    
    -- Code content
    body TEXT, -- Actual Apex code
    length_without_comments INTEGER,
    
    -- Packaging
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Usage tracking
    symbol_table JSONB, -- Methods, properties, inner classes
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, class_name)
);

CREATE TABLE IF NOT EXISTS apex_triggers (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    trigger_name VARCHAR(255) NOT NULL,
    table_enum_or_id VARCHAR(255) NOT NULL, -- Object the trigger is on
    
    -- Trigger properties
    status VARCHAR(20), -- Active, Deleted, Inactive
    api_version DECIMAL(3,1),
    
    -- Trigger events
    before_insert BOOLEAN DEFAULT false,
    before_update BOOLEAN DEFAULT false,
    before_delete BOOLEAN DEFAULT false,
    after_insert BOOLEAN DEFAULT false,
    after_update BOOLEAN DEFAULT false,
    after_delete BOOLEAN DEFAULT false,
    after_undelete BOOLEAN DEFAULT false,
    
    -- Code content
    body TEXT,
    length_without_comments INTEGER,
    
    -- Packaging
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, trigger_name)
);

-- =============================================================================
-- REPORTS (Analytics & Business Intelligence)
-- =============================================================================

CREATE TABLE IF NOT EXISTS reports (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    report_id VARCHAR(50) NOT NULL, -- Salesforce 15/18 char ID
    report_name VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Report structure
    report_format VARCHAR(50), -- tabular, summary, matrix, joined
    report_type_id VARCHAR(50), -- Custom report type or standard
    
    -- Folder organization
    folder_id VARCHAR(50),
    folder_name VARCHAR(255),
    
    -- Report configuration
    historical_snapshot BOOLEAN DEFAULT false,
    show_details BOOLEAN DEFAULT true,
    
    -- Data source
    base_object VARCHAR(255),
    scope VARCHAR(50), -- Everything, My, Queue, etc.
    
    -- Access and sharing
    is_public BOOLEAN DEFAULT false,
    owner_id VARCHAR(50),
    owner_name VARCHAR(255),
    
    -- Usage analytics
    last_run_date TIMESTAMPTZ,
    run_count INTEGER DEFAULT 0,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    raw_describe_result JSONB, -- From Analytics API describe
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, report_id)
);

CREATE TABLE IF NOT EXISTS report_columns (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    report_id VARCHAR(50) NOT NULL,
    column_name VARCHAR(255) NOT NULL,
    
    -- Column properties
    data_type VARCHAR(50),
    label VARCHAR(255),
    sort_direction VARCHAR(10), -- ASC, DESC
    sort_index INTEGER,
    
    -- Field reference
    field_api_name VARCHAR(255),
    object_name VARCHAR(255),
    
    -- Aggregation
    aggregate_type VARCHAR(50), -- SUM, AVG, MAX, MIN, etc.
    
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    FOREIGN KEY (org_id, report_id) REFERENCES reports(org_id, report_id)
);

CREATE TABLE IF NOT EXISTS report_filters (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    report_id VARCHAR(50) NOT NULL,
    
    -- Filter definition
    field_api_name VARCHAR(255) NOT NULL,
    object_name VARCHAR(255),
    operator VARCHAR(50), -- equals, not equal to, greater than, etc.
    filter_value TEXT,
    
    -- Filter properties
    is_runtime_filter BOOLEAN DEFAULT false,
    
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    FOREIGN KEY (org_id, report_id) REFERENCES reports(org_id, report_id)
);

-- =============================================================================
-- DASHBOARDS (Executive Analytics)
-- =============================================================================

CREATE TABLE IF NOT EXISTS dashboards (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    dashboard_id VARCHAR(50) NOT NULL,
    dashboard_name VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Dashboard properties
    left_size VARCHAR(10), -- Medium, Narrow, Wide
    middle_size VARCHAR(10),
    right_size VARCHAR(10),
    
    -- Folder organization
    folder_id VARCHAR(50),
    folder_name VARCHAR(255),
    
    -- Running user (security context)
    running_user_id VARCHAR(50),
    running_user_name VARCHAR(255),
    
    -- Access and sharing
    is_public BOOLEAN DEFAULT false,
    
    -- Usage analytics
    last_viewed_date TIMESTAMPTZ,
    view_count INTEGER DEFAULT 0,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    raw_describe_result JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, dashboard_id)
);

CREATE TABLE IF NOT EXISTS dashboard_components (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    dashboard_id VARCHAR(50) NOT NULL,
    component_id VARCHAR(50) NOT NULL,
    component_name VARCHAR(255),
    
    -- Component type and configuration
    component_type VARCHAR(50), -- Chart, Table, Metric, Gauge, etc.
    chart_type VARCHAR(50), -- Bar, Line, Pie, etc. (if applicable)
    
    -- Position and size
    column_span INTEGER DEFAULT 1,
    row_span INTEGER DEFAULT 1,
    x_position INTEGER,
    y_position INTEGER,
    
    -- Data source
    source_report_id VARCHAR(50),
    source_report_name VARCHAR(255),
    
    -- Display properties
    title VARCHAR(255),
    footer TEXT,
    header TEXT,
    
    -- Component configuration
    display_units VARCHAR(50),
    show_range BOOLEAN DEFAULT false,
    
    raw_component_data JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    FOREIGN KEY (org_id, dashboard_id) REFERENCES dashboards(org_id, dashboard_id),
    UNIQUE(org_id, dashboard_id, component_id)
);

-- =============================================================================
-- SECURITY (Profiles, Permission Sets)
-- =============================================================================

CREATE TABLE IF NOT EXISTS profiles (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    profile_name VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Profile type
    license_type VARCHAR(100), -- Salesforce, Platform, etc.
    user_type VARCHAR(50),
    
    -- Custom profile flag
    custom BOOLEAN DEFAULT false,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, profile_name)
);

CREATE TABLE IF NOT EXISTS permission_sets (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL,
    permission_set_name VARCHAR(255) NOT NULL,
    label VARCHAR(255),
    description TEXT,
    
    -- Permission set properties
    is_custom BOOLEAN DEFAULT true,
    license_type VARCHAR(100),
    
    -- Packaging
    namespace_prefix VARCHAR(50),
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(org_id, permission_set_name)
);

-- =============================================================================
-- INDEXES for Performance
-- =============================================================================

-- Custom Objects & Fields
CREATE INDEX IF NOT EXISTS idx_custom_objects_org ON custom_objects(org_id);
CREATE INDEX IF NOT EXISTS idx_custom_fields_org_object ON custom_fields(org_id, object_api_name);
CREATE INDEX IF NOT EXISTS idx_custom_fields_type ON custom_fields(data_type);

-- Flows
CREATE INDEX IF NOT EXISTS idx_flows_org ON flows(org_id);
CREATE INDEX IF NOT EXISTS idx_flows_status ON flows(status);
CREATE INDEX IF NOT EXISTS idx_flows_trigger_type ON flows(trigger_type);
CREATE INDEX IF NOT EXISTS idx_flows_triggering_object ON flows(triggering_object);

-- Validation Rules
CREATE INDEX IF NOT EXISTS idx_validation_rules_org_object ON validation_rules(org_id, object_api_name);
CREATE INDEX IF NOT EXISTS idx_validation_rules_active ON validation_rules(active);

-- Apex
CREATE INDEX IF NOT EXISTS idx_apex_classes_org ON apex_classes(org_id);
CREATE INDEX IF NOT EXISTS idx_apex_triggers_org ON apex_triggers(org_id);
CREATE INDEX IF NOT EXISTS idx_apex_triggers_object ON apex_triggers(table_enum_or_id);

-- Reports & Dashboards
CREATE INDEX IF NOT EXISTS idx_reports_org ON reports(org_id);
CREATE INDEX IF NOT EXISTS idx_reports_folder ON reports(folder_id);
CREATE INDEX IF NOT EXISTS idx_reports_base_object ON reports(base_object);
CREATE INDEX IF NOT EXISTS idx_dashboards_org ON dashboards(org_id);
CREATE INDEX IF NOT EXISTS idx_dashboard_components_dashboard ON dashboard_components(org_id, dashboard_id);

-- Security
CREATE INDEX IF NOT EXISTS idx_profiles_org ON profiles(org_id);
CREATE INDEX IF NOT EXISTS idx_permission_sets_org ON permission_sets(org_id);

-- =============================================================================
-- IMPACT ANALYSIS VIEWS
-- =============================================================================

-- Field usage across all metadata types
CREATE OR REPLACE VIEW field_usage_analysis AS
SELECT 
    cf.org_id,
    cf.object_api_name,
    cf.field_api_name,
    cf.field_label,
    cf.data_type,
    
    -- Count usage in different metadata types
    COUNT(DISTINCT vr.id) as used_in_validation_rules,
    COUNT(DISTINCT rc.id) as used_in_reports,
    COUNT(DISTINCT rf.id) as used_in_report_filters,
    
    -- Calculate total usage score
    (COUNT(DISTINCT vr.id) + COUNT(DISTINCT rc.id) + COUNT(DISTINCT rf.id)) as total_usage_score,
    
    cf.last_modified_date as field_last_modified
    
FROM custom_fields cf
LEFT JOIN validation_rules vr ON cf.org_id = vr.org_id 
    AND cf.object_api_name = vr.object_api_name
    AND vr.error_condition_formula LIKE '%' || cf.field_api_name || '%'
LEFT JOIN report_columns rc ON cf.org_id = rc.org_id
    AND cf.field_api_name = rc.field_api_name
LEFT JOIN report_filters rf ON cf.org_id = rf.org_id
    AND cf.field_api_name = rf.field_api_name
    
GROUP BY cf.org_id, cf.object_api_name, cf.field_api_name, cf.field_label, 
         cf.data_type, cf.last_modified_date;

-- Comments for documentation
COMMENT ON TABLE custom_objects IS 'Salesforce custom and standard objects with their properties and configurations';
COMMENT ON TABLE custom_fields IS 'All fields on Salesforce objects with detailed type and constraint information';
COMMENT ON TABLE flows IS 'Salesforce flows and process builders with trigger and execution details';
COMMENT ON TABLE validation_rules IS 'Data validation rules with formulas and error configurations';
COMMENT ON TABLE apex_classes IS 'Custom Apex classes with code body and metadata';
COMMENT ON TABLE apex_triggers IS 'Apex triggers with their events and associated objects';
COMMENT ON TABLE reports IS 'Salesforce reports with structure and analytics metadata';
COMMENT ON TABLE dashboards IS 'Salesforce dashboards with component and layout information';
COMMENT ON VIEW field_usage_analysis IS 'Analysis of field usage across validation rules, reports, and other metadata for impact assessment';

