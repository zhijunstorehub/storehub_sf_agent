"""
Multi-Platform Supabase Database Service
Supports metadata extraction and storage across multiple platforms:
Salesforce, Chargebee, BigQuery, Intercom, Redshift, Metabase, NetSuite, etc.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any, Union
from uuid import UUID, uuid4
from enum import Enum

from supabase import create_client, Client
import asyncpg
from sqlalchemy import create_engine, text

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PlatformType(str, Enum):
    SALESFORCE = "salesforce"
    INTERCOM = "intercom"
    CHARGEBEE = "chargebee"
    REDSHIFT = "redshift"
    BIGQUERY = "bigquery"
    METABASE = "metabase"
    NETSUITE = "netsuite"
    USERFLOW = "userflow"
    MIXPANEL = "mixpanel"
    META_ADS = "meta_ads"
    GOOGLE_ADS = "google_ads"
    MICROSOFT_ADS = "microsoft_ads"
    TIKTOK_ADS = "tiktok_ads"
    STOREHUB = "storehub"
    TALKHUB = "talkhub"

class MetadataType(str, Enum):
    # Salesforce
    CUSTOM_OBJECT = "custom_object"
    FLOW = "flow"
    VALIDATION_RULE = "validation_rule"
    APEX_CLASS = "apex_class"
    APEX_TRIGGER = "apex_trigger"
    LAYOUT = "layout"
    PROFILE = "profile"
    PERMISSION_SET = "permission_set"
    REPORT = "report"
    DASHBOARD = "dashboard"
    
    # Data Warehouse
    TABLE = "table"
    VIEW = "view"
    SCHEMA = "schema"
    QUERY = "query"
    
    # Marketing
    CAMPAIGN = "campaign"
    AD_SET = "ad_set"
    AD = "ad"
    AUDIENCE = "audience"
    
    # Support
    TICKET_TYPE = "ticket_type"
    WORKFLOW = "workflow"
    MACRO = "macro"
    
    # Finance
    SUBSCRIPTION_PLAN = "subscription_plan"
    PRICING_TABLE = "pricing_table"
    COUPON = "coupon"
    
    # Analytics
    METRIC = "metric"
    DIMENSION = "dimension"
    CHART = "chart"

class MetadataCategory(str, Enum):
    CORE_BUSINESS = "core_business"
    AUTOMATION = "automation"
    USER_EXPERIENCE = "user_experience"
    SECURITY = "security"
    ANALYTICS = "analytics"
    INTEGRATION = "integration"
    DATA_WAREHOUSE = "data_warehouse"
    MARKETING = "marketing"
    FINANCE = "finance"
    CUSTOMER_SUPPORT = "customer_support"

class MultiPlatformSupabaseService:
    """
    Enhanced Supabase service for multi-platform metadata management.
    """
    
    def __init__(self, supabase_url: str, supabase_key: str, service_role_key: str = None):
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        self.service_role_key = service_role_key or supabase_key
        
        # Initialize clients
        self.client = create_client(supabase_url, supabase_key)
        self.admin_client = create_client(supabase_url, self.service_role_key)
        
        logger.info("✅ Multi-Platform Supabase service initialized")

    def close(self):
        """Close database connections."""
        # Supabase client doesn't need explicit closing
        pass

    # Platform Management
    async def create_platform(self, org_id: str, platform_data: Dict) -> Dict:
        """Create or update a platform configuration."""
        try:
            platform_record = {
                "organization_id": org_id,
                "platform_type": platform_data["platform_type"],
                "platform_name": platform_data["platform_name"],
                "connection_config": platform_data.get("connection_config", {}),
                "is_active": platform_data.get("is_active", True),
                "is_connected": platform_data.get("is_connected", False),
                "api_version": platform_data.get("api_version"),
                "enabled_metadata_types": platform_data.get("enabled_metadata_types", []),
                "extraction_priority": platform_data.get("extraction_priority", 5)
            }
            
            result = self.client.table("platforms").upsert(
                platform_record,
                on_conflict="organization_id,platform_type"
            ).execute()
            
            logger.info(f"✅ Platform {platform_data['platform_name']} configured for org {org_id}")
            return result.data[0] if result.data else {}
            
        except Exception as e:
            logger.error(f"❌ Error creating platform: {e}")
            raise

    async def get_platforms(self, org_id: str, platform_type: Optional[PlatformType] = None) -> List[Dict]:
        """Get all platforms for an organization."""
        try:
            query = self.client.table("platforms").select("*").eq("organization_id", org_id)
            
            if platform_type:
                query = query.eq("platform_type", platform_type.value)
            
            result = query.execute()
            return result.data or []
            
        except Exception as e:
            logger.error(f"❌ Error fetching platforms: {e}")
            raise

    # Metadata Object Management
    async def upsert_metadata_object(self, org_id: str, platform_id: str, object_data: Dict) -> Dict:
        """Insert or update a metadata object."""
        try:
            object_record = {
                "organization_id": org_id,
                "platform_id": platform_id,
                "object_name": object_data["object_name"],
                "object_label": object_data.get("object_label"),
                "object_type": object_data["object_type"],
                "category": object_data.get("category"),
                "platform_object_id": object_data.get("platform_object_id"),
                "is_custom": object_data.get("is_custom", False),
                "is_active": object_data.get("is_active", True),
                "description": object_data.get("description"),
                "platform_metadata": object_data.get("platform_metadata", {}),
                "record_count": object_data.get("record_count"),
                "usage_frequency": object_data.get("usage_frequency", 0),
                "business_impact_score": object_data.get("business_impact_score"),
                "is_queryable": object_data.get("is_queryable", True),
                "is_searchable": object_data.get("is_searchable", True),
                "last_synced_at": datetime.now().isoformat()
            }
            
            result = self.client.table("metadata_objects").upsert(
                object_record,
                on_conflict="organization_id,platform_id,object_name,object_type"
            ).execute()
            
            logger.info(f"✅ Upserted metadata object: {object_data['object_name']}")
            return result.data[0] if result.data else {}
            
        except Exception as e:
            logger.error(f"❌ Error upserting metadata object: {e}")
            raise

    async def get_metadata_objects(
        self, 
        org_id: str, 
        platform_id: Optional[str] = None,
        object_type: Optional[MetadataType] = None,
        category: Optional[MetadataCategory] = None
    ) -> List[Dict]:
        """Get metadata objects with filtering."""
        try:
            query = self.client.table("metadata_objects").select("*").eq("organization_id", org_id)
            
            if platform_id:
                query = query.eq("platform_id", platform_id)
            if object_type:
                query = query.eq("object_type", object_type.value)
            if category:
                query = query.eq("category", category.value)
                
            result = query.execute()
            return result.data or []
            
        except Exception as e:
            logger.error(f"❌ Error fetching metadata objects: {e}")
            raise

    # Flow-specific methods
    async def store_flows_metadata(self, org_id: str, platform_id: str, flows_data: Dict) -> Dict:
        """Store flows metadata from comprehensive metadata service."""
        try:
            stored_flows = []
            
            if flows_data.get("success") and flows_data.get("flows", {}).get("items"):
                flows = flows_data["flows"]
                
                # Create metadata objects for each flow
                for flow_name in flows["items"]:
                    flow_object = {
                        "object_name": flow_name,
                        "object_label": flow_name.replace("_", " ").title(),
                        "object_type": MetadataType.FLOW.value,
                        "category": MetadataCategory.AUTOMATION.value,
                        "platform_object_id": flow_name,
                        "is_custom": True,  # Most flows are custom
                        "description": f"Salesforce Flow: {flow_name}",
                        "platform_metadata": {
                            "flow_name": flow_name,
                            "extracted_at": flows.get("extracted_at"),
                            "extraction_method": "sf_cli_metadata_list"
                        },
                        "business_impact_score": 7.0,  # Flows are generally high impact
                        "usage_frequency": 1
                    }
                    
                    result = await self.upsert_metadata_object(org_id, platform_id, flow_object)
                    stored_flows.append(result)
            
            return {
                "success": True,
                "stored_count": len(stored_flows),
                "flows": stored_flows,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error storing flows metadata: {e}")
            raise

    async def get_flows_for_display(self, org_id: str, platform_id: str) -> List[Dict]:
        """Get flows formatted for frontend display."""
        try:
            flows = await self.get_metadata_objects(
                org_id=org_id,
                platform_id=platform_id,
                object_type=MetadataType.FLOW
            )
            
            # Transform for frontend
            display_flows = []
            for i, flow in enumerate(flows):
                display_flow = {
                    "id": str(i + 1),
                    "name": flow["object_name"],
                    "type": "Flow",
                    "status": "Active" if flow.get("is_active", True) else "Inactive",
                    "description": flow.get("description", "Salesforce Flow"),
                    "last_modified": flow.get("updated_at", flow.get("created_at", "")),
                    "version": "1.0",
                    "trigger_type": "Unknown",
                    "business_impact": flow.get("business_impact_score", 5.0),
                    "platform_metadata": flow.get("platform_metadata", {})
                }
                display_flows.append(display_flow)
            
            return display_flows
            
        except Exception as e:
            logger.error(f"❌ Error getting flows for display: {e}")
            raise

    # Cross-platform search
    async def search_metadata_cross_platform(
        self, 
        org_id: str, 
        search_term: str,
        platforms: Optional[List[str]] = None,
        metadata_types: Optional[List[str]] = None
    ) -> List[Dict]:
        """Search metadata across all platforms."""
        try:
            # Build search query
            query = self.client.table("metadata_objects").select("""
                *,
                platforms (platform_type, platform_name)
            """).eq("organization_id", org_id)
            
            # Apply filters
            if platforms:
                query = query.in_("platform_id", platforms)
            if metadata_types:
                query = query.in_("object_type", metadata_types)
            
            # Text search on object name and description
            query = query.or_(
                f"object_name.ilike.%{search_term}%,"
                f"object_label.ilike.%{search_term}%,"
                f"description.ilike.%{search_term}%"
            )
            
            result = query.execute()
            return result.data or []
            
        except Exception as e:
            logger.error(f"❌ Error in cross-platform search: {e}")
            raise

    # Analytics and summary methods
    async def get_platform_summary(self, org_id: str) -> Dict:
        """Get comprehensive platform summary with metadata counts."""
        try:
            # Get platform overview
            platforms_result = self.client.table("v_platform_summary").select("*").eq("org_name", org_id).execute()
            
            return {
                "success": True,
                "platforms": platforms_result.data or [],
                "total_platforms": len(platforms_result.data or []),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting platform summary: {e}")
            raise

    # Migration helper
    async def migrate_legacy_salesforce_data(self, org_id: str) -> Dict:
        """Migrate existing Salesforce data to multi-platform schema."""
        try:
            # Call the migration function in the database
            query = text("""
                SELECT migrate_salesforce_data_to_multiplatform(:org_id);
            """)
            
            # This would need to be implemented with SQLAlchemy for complex operations
            # For now, return a placeholder
            
            return {
                "success": True,
                "message": "Migration function ready - needs SQLAlchemy implementation",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error in migration: {e}")
            raise

# Example usage and initialization
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Initialize service
    service = MultiPlatformSupabaseService(
        supabase_url=os.getenv("SUPABASE_URL"),
        supabase_key=os.getenv("SUPABASE_ANON_KEY"),
        service_role_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    )
    
    # Example: Create Salesforce platform
    asyncio.run(service.create_platform(
        org_id="test-org-id",
        platform_data={
            "platform_type": PlatformType.SALESFORCE.value,
            "platform_name": "Salesforce Production",
            "is_connected": True,
            "enabled_metadata_types": [
                MetadataType.CUSTOM_OBJECT.value,
                MetadataType.FLOW.value,
                MetadataType.VALIDATION_RULE.value
            ]
        }
    ))
    
    logger.info("✅ Multi-platform service example completed")

