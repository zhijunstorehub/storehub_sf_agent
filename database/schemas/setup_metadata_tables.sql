-- Comprehensive Metadata Tables for Salesforce AI Colleague
-- This script creates the necessary tables to store various types of Salesforce metadata

-- Main metadata table for all types of Salesforce metadata
CREATE TABLE IF NOT EXISTS salesforce_metadata (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    platform VARCHAR(50) NOT NULL DEFAULT 'salesforce',
    metadata_type VARCHAR(100) NOT NULL,
    full_name VARCHAR(500) NOT NULL,
    name VARCHAR(255) NOT NULL,
    object_name VARCHAR(255), -- For field-level metadata like ValidationRule.ObjectName.RuleName
    salesforce_id VARCHAR(50),
    file_name VARCHAR(500),
    created_date TIMESTAMPTZ,
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    manageable_state VARCHAR(50),
    namespace_prefix VARCHAR(50),
    category VARCHAR(100),
    
    -- Analytics-specific fields
    folder_id VARCHAR(50), -- For reports/dashboards folder organization
    folder_name VARCHAR(255),
    format VARCHAR(50), -- Report format (tabular, summary, matrix, etc.)
    type VARCHAR(100), -- Dashboard component type, report type, etc.
    
    raw_metadata JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Create unique constraint to prevent duplicates
    UNIQUE(platform, metadata_type, full_name)
);

-- Index for performance
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_type ON salesforce_metadata(metadata_type);
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_platform ON salesforce_metadata(platform);
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_category ON salesforce_metadata(category);
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_object_name ON salesforce_metadata(object_name);
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_name ON salesforce_metadata(name);
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_full_name ON salesforce_metadata(full_name);

-- GIN index for JSON search
CREATE INDEX IF NOT EXISTS idx_salesforce_metadata_raw_metadata ON salesforce_metadata USING GIN (raw_metadata);

-- Metadata type definitions table
CREATE TABLE IF NOT EXISTS metadata_type_definitions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    metadata_type VARCHAR(100) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    api_name VARCHAR(100),
    supports_list BOOLEAN DEFAULT true,
    requires_describe BOOLEAN DEFAULT false,
    priority INTEGER DEFAULT 3,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(platform, metadata_type)
);

-- Insert metadata type definitions
INSERT INTO metadata_type_definitions (platform, metadata_type, display_name, category, description, api_name, priority) VALUES
('salesforce', 'CustomObject', 'Custom Objects', 'Core Business', 'Standard and custom objects with field relationships', 'CustomObject', 1),
('salesforce', 'Flow', 'Flows', 'Automation', 'Automation workflows and process builders', 'Flow', 1),
('salesforce', 'ValidationRule', 'Validation Rules', 'Automation', 'Data quality rules and business constraints', 'ValidationRule', 1),
('salesforce', 'ApexClass', 'Apex Classes', 'Automation', 'Custom business logic and integrations', 'ApexClass', 1),
('salesforce', 'ApexTrigger', 'Apex Triggers', 'Automation', 'Data automation triggers', 'ApexTrigger', 1),
('salesforce', 'Profile', 'Profiles', 'Security', 'User profiles and system-wide permissions', 'Profile', 1),
('salesforce', 'PermissionSet', 'Permission Sets', 'Security', 'Granular permission sets', 'PermissionSet', 1),
('salesforce', 'Layout', 'Page Layouts', 'User Experience', 'Page layouts and field visibility', 'Layout', 2),
('salesforce', 'ListView', 'List Views', 'User Experience', 'List views and data access patterns', 'ListView', 2),
('salesforce', 'CustomApplication', 'Custom Applications', 'User Experience', 'Custom apps and navigation', 'CustomApplication', 2),
('salesforce', 'WorkflowRule', 'Workflow Rules', 'Automation', 'Legacy workflow automation rules', 'WorkflowRule', 2),
('salesforce', 'ConnectedApp', 'Connected Apps', 'Integration', 'External system integrations', 'ConnectedApp', 3),
('salesforce', 'Report', 'Reports', 'Analytics', 'Business intelligence reports', 'Report', 2),
('salesforce', 'Dashboard', 'Dashboards', 'Analytics', 'Executive dashboards and metrics', 'Dashboard', 2),
('salesforce', 'RecordType', 'Record Types', 'Core Business', 'Business process variations', 'RecordType', 1),
('salesforce', 'CustomTab', 'Custom Tabs', 'User Experience', 'Custom tabs and navigation', 'CustomTab', 2),
('salesforce', 'Role', 'Roles', 'Security', 'User roles and hierarchy', 'Role', 2)
ON CONFLICT (platform, metadata_type) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    category = EXCLUDED.category,
    description = EXCLUDED.description,
    api_name = EXCLUDED.api_name,
    priority = EXCLUDED.priority,
    updated_at = NOW();

-- Metadata extraction jobs table
CREATE TABLE IF NOT EXISTS metadata_extraction_jobs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    metadata_types TEXT[], -- Array of metadata types to extract
    priority_filter INTEGER DEFAULT 3,
    status VARCHAR(50) DEFAULT 'pending', -- pending, running, completed, failed
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    total_types INTEGER DEFAULT 0,
    successful_types INTEGER DEFAULT 0,
    failed_types INTEGER DEFAULT 0,
    total_items INTEGER DEFAULT 0,
    error_message TEXT,
    extraction_summary JSONB,
    created_by VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for extraction jobs
CREATE INDEX IF NOT EXISTS idx_extraction_jobs_platform ON metadata_extraction_jobs(platform);
CREATE INDEX IF NOT EXISTS idx_extraction_jobs_status ON metadata_extraction_jobs(status);
CREATE INDEX IF NOT EXISTS idx_extraction_jobs_created_at ON metadata_extraction_jobs(created_at);

-- Metadata statistics view
CREATE OR REPLACE VIEW metadata_statistics AS
SELECT 
    sm.platform,
    sm.metadata_type,
    mtd.display_name,
    mtd.category,
    COUNT(*) as item_count,
    COUNT(DISTINCT sm.object_name) as object_count,
    MIN(sm.created_date) as earliest_item,
    MAX(sm.last_modified_date) as latest_modified,
    MAX(sm.extracted_at) as last_extracted
FROM salesforce_metadata sm
JOIN metadata_type_definitions mtd ON sm.platform = mtd.platform AND sm.metadata_type = mtd.metadata_type
GROUP BY sm.platform, sm.metadata_type, mtd.display_name, mtd.category;

-- Metadata summary by category view
CREATE OR REPLACE VIEW metadata_category_summary AS
SELECT 
    ms.platform,
    ms.category,
    COUNT(DISTINCT ms.metadata_type) as type_count,
    SUM(ms.item_count) as total_items,
    MAX(ms.last_extracted) as last_updated
FROM metadata_statistics ms
GROUP BY ms.platform, ms.category;

-- Enable Row Level Security (optional)
-- ALTER TABLE salesforce_metadata ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE metadata_type_definitions ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE metadata_extraction_jobs ENABLE ROW LEVEL SECURITY;

-- Grant permissions (adjust as needed for your setup)
-- GRANT ALL ON salesforce_metadata TO authenticated;
-- GRANT ALL ON metadata_type_definitions TO authenticated;
-- GRANT ALL ON metadata_extraction_jobs TO authenticated;

-- Specialized table for report analytics metadata
CREATE TABLE IF NOT EXISTS salesforce_reports_analytics (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    report_id VARCHAR(50) NOT NULL UNIQUE,
    report_name VARCHAR(255) NOT NULL,
    folder_id VARCHAR(50),
    folder_name VARCHAR(255),
    format VARCHAR(50), -- tabular, summary, matrix, joined
    report_type VARCHAR(100),
    description TEXT,
    
    -- Data source information
    base_object VARCHAR(255), -- Primary object (Account, Contact, etc.)
    child_objects TEXT[], -- Related objects included
    custom_objects TEXT[], -- Custom objects referenced
    
    -- Report structure
    columns JSONB, -- Column definitions and field references
    filters JSONB, -- Applied filters and criteria
    groupings JSONB, -- Grouping levels and sort orders
    charts JSONB, -- Chart configurations if any
    
    -- Usage and performance
    last_run_date TIMESTAMPTZ,
    run_count INTEGER DEFAULT 0,
    avg_runtime_ms INTEGER,
    user_access_count INTEGER DEFAULT 0,
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_analytics_data JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Specialized table for dashboard analytics metadata  
CREATE TABLE IF NOT EXISTS salesforce_dashboards_analytics (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    dashboard_id VARCHAR(50) NOT NULL UNIQUE,
    dashboard_name VARCHAR(255) NOT NULL,
    folder_id VARCHAR(50),
    folder_name VARCHAR(255),
    description TEXT,
    
    -- Dashboard structure
    components JSONB, -- Dashboard components and their configurations
    layout JSONB, -- Layout and positioning information
    running_user_id VARCHAR(50),
    running_user_name VARCHAR(255),
    
    -- Data sources
    source_reports TEXT[], -- Report IDs that feed this dashboard
    referenced_objects TEXT[], -- All objects referenced across components
    referenced_fields TEXT[], -- All fields referenced across components
    
    -- Usage and performance
    last_viewed_date TIMESTAMPTZ,
    view_count INTEGER DEFAULT 0,
    user_access_count INTEGER DEFAULT 0,
    refresh_frequency VARCHAR(50), -- how often dashboard data refreshes
    
    -- Metadata
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    raw_analytics_data JSONB,
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Report field dependencies table for impact analysis
CREATE TABLE IF NOT EXISTS report_field_dependencies (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    report_id VARCHAR(50) NOT NULL,
    object_name VARCHAR(255) NOT NULL,
    field_name VARCHAR(255) NOT NULL,
    field_api_name VARCHAR(255) NOT NULL,
    usage_type VARCHAR(50), -- column, filter, grouping, sorting, formula
    is_critical BOOLEAN DEFAULT false, -- if removing this field would break the report
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    FOREIGN KEY (report_id) REFERENCES salesforce_reports_analytics(report_id) ON DELETE CASCADE,
    UNIQUE(report_id, object_name, field_name, usage_type)
);

-- Dashboard component dependencies table
CREATE TABLE IF NOT EXISTS dashboard_component_dependencies (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    dashboard_id VARCHAR(50) NOT NULL,
    component_id VARCHAR(50) NOT NULL,
    component_name VARCHAR(255),
    component_type VARCHAR(50), -- chart, table, metric, filter
    source_report_id VARCHAR(50), -- if component uses a report as data source
    
    -- Field dependencies
    object_name VARCHAR(255),
    field_name VARCHAR(255),
    field_api_name VARCHAR(255),
    usage_type VARCHAR(50),
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    FOREIGN KEY (dashboard_id) REFERENCES salesforce_dashboards_analytics(dashboard_id) ON DELETE CASCADE,
    UNIQUE(dashboard_id, component_id, object_name, field_name, usage_type)
);

-- Indexes for analytics tables
CREATE INDEX IF NOT EXISTS idx_reports_analytics_folder ON salesforce_reports_analytics(folder_id);
CREATE INDEX IF NOT EXISTS idx_reports_analytics_base_object ON salesforce_reports_analytics(base_object);
CREATE INDEX IF NOT EXISTS idx_reports_analytics_last_run ON salesforce_reports_analytics(last_run_date);

CREATE INDEX IF NOT EXISTS idx_dashboards_analytics_folder ON salesforce_dashboards_analytics(folder_id);
CREATE INDEX IF NOT EXISTS idx_dashboards_analytics_running_user ON salesforce_dashboards_analytics(running_user_id);

CREATE INDEX IF NOT EXISTS idx_report_field_deps_report ON report_field_dependencies(report_id);
CREATE INDEX IF NOT EXISTS idx_report_field_deps_field ON report_field_dependencies(object_name, field_name);

CREATE INDEX IF NOT EXISTS idx_dashboard_comp_deps_dashboard ON dashboard_component_dependencies(dashboard_id);
CREATE INDEX IF NOT EXISTS idx_dashboard_comp_deps_field ON dashboard_component_dependencies(object_name, field_name);

-- View for impact analysis
CREATE OR REPLACE VIEW field_impact_analysis AS
SELECT 
    rfd.object_name,
    rfd.field_name,
    rfd.field_api_name,
    'Report' as source_type,
    COUNT(DISTINCT rfd.report_id) as usage_count,
    STRING_AGG(DISTINCT rfd.usage_type, ', ') as usage_types,
    COUNT(CASE WHEN rfd.is_critical THEN 1 END) as critical_usages
FROM report_field_dependencies rfd
GROUP BY rfd.object_name, rfd.field_name, rfd.field_api_name

UNION ALL

SELECT 
    dcd.object_name,
    dcd.field_name, 
    dcd.field_api_name,
    'Dashboard' as source_type,
    COUNT(DISTINCT dcd.dashboard_id) as usage_count,
    STRING_AGG(DISTINCT dcd.usage_type, ', ') as usage_types,
    0 as critical_usages -- dashboards inherit criticality from reports
FROM dashboard_component_dependencies dcd
WHERE dcd.object_name IS NOT NULL AND dcd.field_name IS NOT NULL
GROUP BY dcd.object_name, dcd.field_name, dcd.field_api_name;

COMMENT ON TABLE salesforce_metadata IS 'Stores all types of Salesforce metadata items';
COMMENT ON TABLE metadata_type_definitions IS 'Defines available metadata types and their configurations';
COMMENT ON TABLE metadata_extraction_jobs IS 'Tracks metadata extraction job history and status';
COMMENT ON TABLE salesforce_reports_analytics IS 'Detailed analytics metadata for Salesforce reports';
COMMENT ON TABLE salesforce_dashboards_analytics IS 'Detailed analytics metadata for Salesforce dashboards';
COMMENT ON TABLE report_field_dependencies IS 'Tracks which fields are used by which reports for impact analysis';
COMMENT ON TABLE dashboard_component_dependencies IS 'Tracks dashboard component dependencies on fields and reports';
COMMENT ON VIEW metadata_statistics IS 'Provides summary statistics for each metadata type';
COMMENT ON VIEW metadata_category_summary IS 'Provides summary statistics by category';
COMMENT ON VIEW field_impact_analysis IS 'Shows field usage across reports and dashboards for impact analysis';
