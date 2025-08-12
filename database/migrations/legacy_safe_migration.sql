-- SAFE MIGRATION PLAN - Preserves Existing Data
-- Creates new tables alongside existing ones, no data loss

-- Step 1: Create the new metadata table (different name to avoid conflicts)
CREATE TABLE IF NOT EXISTS salesforce_metadata_new (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    org_id VARCHAR(50) NOT NULL DEFAULT 'default',
    platform VARCHAR(50) NOT NULL DEFAULT 'salesforce',
    metadata_type VARCHAR(100) NOT NULL,
    
    -- Core identification
    full_name VARCHAR(500) NOT NULL,
    display_name VARCHAR(255),
    salesforce_id VARCHAR(50),
    
    -- Common fields that apply to most metadata types
    object_name VARCHAR(255), -- For object-specific metadata like ValidationRule.Account.RuleName
    status VARCHAR(50), -- Active/Inactive/Draft/etc
    description TEXT,
    
    -- Ownership and timestamps
    created_by_id VARCHAR(50),
    created_by_name VARCHAR(255),
    created_date TIMESTAMPTZ,
    last_modified_by_id VARCHAR(50),
    last_modified_by_name VARCHAR(255),
    last_modified_date TIMESTAMPTZ,
    
    -- Package info
    manageable_state VARCHAR(50), -- unmanaged, managed, installed
    namespace_prefix VARCHAR(50),
    
    -- Store everything else as JSON for flexibility
    metadata_details JSONB, -- Structured metadata (searchable)
    raw_metadata JSONB, -- Full raw response from Salesforce
    
    -- Tracking
    extracted_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Ensure uniqueness
    UNIQUE(org_id, platform, metadata_type, full_name)
);

-- Step 2: Create metadata type config table (safe name)
CREATE TABLE IF NOT EXISTS metadata_type_config (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    metadata_type VARCHAR(100) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    api_name VARCHAR(100),
    priority INTEGER DEFAULT 3,
    is_active BOOLEAN DEFAULT true,
    extraction_notes TEXT,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(platform, metadata_type)
);

-- Step 3: Basic performance indexes
CREATE INDEX IF NOT EXISTS idx_metadata_new_org_type ON salesforce_metadata_new(org_id, metadata_type);
CREATE INDEX IF NOT EXISTS idx_metadata_new_object ON salesforce_metadata_new(object_name);
CREATE INDEX IF NOT EXISTS idx_metadata_new_status ON salesforce_metadata_new(status);
CREATE INDEX IF NOT EXISTS idx_metadata_new_extracted ON salesforce_metadata_new(extracted_at);
CREATE INDEX IF NOT EXISTS idx_metadata_new_modified ON salesforce_metadata_new(last_modified_date);

-- Step 4: JSON indexes for searching metadata details
CREATE INDEX IF NOT EXISTS idx_metadata_new_details_gin ON salesforce_metadata_new USING GIN (metadata_details);
CREATE INDEX IF NOT EXISTS idx_metadata_new_raw_gin ON salesforce_metadata_new USING GIN (raw_metadata);

-- Step 5: Migrate existing salesforce_objects data to new table
INSERT INTO salesforce_metadata_new (
    org_id,
    platform, 
    metadata_type,
    full_name,
    display_name,
    salesforce_id,
    object_name,
    status,
    description,
    metadata_details,
    raw_metadata,
    extracted_at
)
SELECT 
    COALESCE(organization_id, 'default') as org_id,
    'salesforce' as platform,
    'CustomObject' as metadata_type,
    object_name as full_name,
    COALESCE(object_label, object_name) as display_name,
    id as salesforce_id,
    object_name,
    CASE WHEN is_custom THEN 'Active' ELSE 'Standard' END as status,
    description,
    jsonb_build_object(
        'object_type', object_type,
        'is_custom', is_custom,
        'object_label', object_label
    ) as metadata_details,
    jsonb_build_object(
        'id', id,
        'object_name', object_name,
        'object_label', object_label,
        'object_type', object_type,
        'is_custom', is_custom,
        'description', description,
        'organization_id', organization_id
    ) as raw_metadata,
    NOW() as extracted_at
FROM salesforce_objects
WHERE object_name IS NOT NULL;

-- Step 6: Simple analytics views for new table
CREATE OR REPLACE VIEW metadata_summary_new AS
SELECT 
    org_id,
    platform,
    metadata_type,
    mtc.display_name,
    mtc.category,
    COUNT(*) as item_count,
    COUNT(DISTINCT object_name) FILTER (WHERE object_name IS NOT NULL) as object_count,
    MIN(created_date) as earliest_created,
    MAX(last_modified_date) as latest_modified,
    MAX(extracted_at) as last_extracted
FROM salesforce_metadata_new sm
LEFT JOIN metadata_type_config mtc ON sm.platform = mtc.platform AND sm.metadata_type = mtc.metadata_type
GROUP BY org_id, platform, metadata_type, mtc.display_name, mtc.category;

-- Step 7: Insert metadata type configurations
INSERT INTO metadata_type_config (platform, metadata_type, display_name, category, description, api_name, priority) VALUES
('salesforce', 'CustomObject', 'Objects', 'Core Business', 'Standard and custom objects', 'CustomObject', 1),
('salesforce', 'Flow', 'Flows', 'Automation', 'Process automation workflows', 'Flow', 1),
('salesforce', 'ValidationRule', 'Validation Rules', 'Automation', 'Data quality rules', 'ValidationRule', 1),
('salesforce', 'ApexClass', 'Apex Classes', 'Automation', 'Custom business logic', 'ApexClass', 1),
('salesforce', 'ApexTrigger', 'Apex Triggers', 'Automation', 'Data automation triggers', 'ApexTrigger', 1),
('salesforce', 'Profile', 'Profiles', 'Security', 'User profiles and permissions', 'Profile', 1),
('salesforce', 'PermissionSet', 'Permission Sets', 'Security', 'Granular permission sets', 'PermissionSet', 1),
('salesforce', 'Layout', 'Page Layouts', 'User Experience', 'Page layouts and field visibility', 'Layout', 2),
('salesforce', 'ListView', 'List Views', 'User Experience', 'Data access patterns', 'ListView', 2),
('salesforce', 'CustomApplication', 'Custom Applications', 'User Experience', 'Custom apps and navigation', 'CustomApplication', 2),
('salesforce', 'WorkflowRule', 'Workflow Rules', 'Automation', 'Legacy workflow rules', 'WorkflowRule', 2),
('salesforce', 'ConnectedApp', 'Connected Apps', 'Integration', 'External integrations', 'ConnectedApp', 3),
('salesforce', 'Report', 'Reports', 'Analytics', 'Business intelligence reports', 'Report', 2),
('salesforce', 'Dashboard', 'Dashboards', 'Analytics', 'Executive dashboards', 'Dashboard', 2)
ON CONFLICT (platform, metadata_type) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    category = EXCLUDED.category,
    description = EXCLUDED.description,
    updated_at = NOW();

-- Comments
COMMENT ON TABLE salesforce_metadata_new IS 'New unified metadata storage - migrated from existing tables plus new extractions';
COMMENT ON TABLE metadata_type_config IS 'Configuration and categorization for metadata types';
COMMENT ON VIEW metadata_summary_new IS 'Summary statistics by metadata type for new table';

-- Verification queries (run these after migration to check)
-- SELECT 'Objects migrated:', COUNT(*) FROM salesforce_metadata_new WHERE metadata_type = 'CustomObject';
-- SELECT 'Metadata types configured:', COUNT(*) FROM metadata_type_config;
-- SELECT * FROM metadata_summary_new;

