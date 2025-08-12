"""
Comprehensive Metadata Service

Collects all types of Salesforce metadata to build a complete picture
for AI analysis combining metadata, actual data, and business context.
"""

import asyncio
import logging
import json
import subprocess
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class MetadataCategory(Enum):
    """Categories of metadata for prioritized collection."""
    CORE_BUSINESS = "core_business"          # Objects, Fields, Relationships
    AUTOMATION = "automation"                # Flows, Triggers, Validation Rules
    SECURITY = "security"                    # Profiles, Permission Sets, Sharing Rules
    USER_EXPERIENCE = "user_experience"      # Layouts, List Views, Apps
    ANALYTICS = "analytics"                  # Reports, Dashboards
    INTEGRATION = "integration"              # APIs, Connected Apps, External Objects

@dataclass
class MetadataTypeConfig:
    """Configuration for each metadata type."""
    name: str
    category: MetadataCategory
    api_name: str
    priority: int  # 1-5, where 1 is highest priority
    requires_describe: bool = False
    supports_list: bool = True
    child_metadata: List[str] = None

class ComprehensiveMetadataService:
    """Service to extract and analyze all types of Salesforce metadata."""
    
    def __init__(self, org_alias: str = "sandbox"):
        self.org_alias = org_alias
        self.metadata_types = self._initialize_metadata_types()
        
    def _initialize_metadata_types(self) -> Dict[str, MetadataTypeConfig]:
        """Initialize all metadata types we want to collect."""
        return {
            # PHASE 1: CRITICAL BUSINESS INTELLIGENCE (Priority 1)
            
            # Core Business Logic & Data Model
            "CustomObject": MetadataTypeConfig(
                name="Custom Objects",
                category=MetadataCategory.CORE_BUSINESS,
                api_name="CustomObject",
                priority=1,
                requires_describe=False  # Use sobject describe separately
            ),
            "RecordType": MetadataTypeConfig(
                name="Record Types",
                category=MetadataCategory.CORE_BUSINESS,
                api_name="RecordType",
                priority=1,
                requires_describe=False  # No universal describe command
            ),
            
            # Business Process Automation (HIGH IMPACT)
            "Flow": MetadataTypeConfig(
                name="Flows",
                category=MetadataCategory.AUTOMATION,
                api_name="Flow", 
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            "ValidationRule": MetadataTypeConfig(
                name="Validation Rules",
                category=MetadataCategory.AUTOMATION,
                api_name="ValidationRule",
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            
            # Custom Code & Business Logic (HIGH IMPACT)
            "ApexClass": MetadataTypeConfig(
                name="Apex Classes", 
                category=MetadataCategory.AUTOMATION,
                api_name="ApexClass",
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            "ApexTrigger": MetadataTypeConfig(
                name="Apex Triggers",
                category=MetadataCategory.AUTOMATION,
                api_name="ApexTrigger",
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            
            # User Experience & Interface (HIGH IMPACT)
            "Layout": MetadataTypeConfig(
                name="Page Layouts",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="Layout",
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            
            # Security & Access Control (HIGH IMPACT)
            "Profile": MetadataTypeConfig(
                name="Profiles",
                category=MetadataCategory.SECURITY,
                api_name="Profile",
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            "PermissionSet": MetadataTypeConfig(
                name="Permission Sets",
                category=MetadataCategory.SECURITY,
                api_name="PermissionSet", 
                priority=1,
                requires_describe=False  # Focus on listing for now
            ),
            
            # PHASE 2: ANALYTICS & REPORTING (Priority 2)
            
            # Business Intelligence
            "Report": MetadataTypeConfig(
                name="Reports",
                category=MetadataCategory.ANALYTICS,
                api_name="Report",
                priority=2,
                requires_describe=True
            ),
            "Dashboard": MetadataTypeConfig(
                name="Dashboards",
                category=MetadataCategory.ANALYTICS,
                api_name="Dashboard",
                priority=2,
                requires_describe=True
            ),
            "ReportType": MetadataTypeConfig(
                name="Report Types",
                category=MetadataCategory.ANALYTICS,
                api_name="ReportType",
                priority=2,
                requires_describe=True
            ),
            
            # User Interface & Navigation
            "ListView": MetadataTypeConfig(
                name="List Views",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="ListView",
                priority=2
            ),
            "CustomApplication": MetadataTypeConfig(
                name="Custom Apps",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="CustomApplication",
                priority=2
            ),
            "CustomTab": MetadataTypeConfig(
                name="Custom Tabs",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="CustomTab",
                priority=2
            ),
            
            # Advanced Security
            "SharingRules": MetadataTypeConfig(
                name="Sharing Rules",
                category=MetadataCategory.SECURITY,
                api_name="SharingRules",
                priority=2,
                child_metadata=["SharingOwnerRule", "SharingCriteriaRule"]
            ),
            "Role": MetadataTypeConfig(
                name="Roles",
                category=MetadataCategory.SECURITY,
                api_name="Role",
                priority=2
            ),
            
            # Legacy Automation (for completeness)
            "WorkflowRule": MetadataTypeConfig(
                name="Workflow Rules",
                category=MetadataCategory.AUTOMATION,
                api_name="WorkflowRule",
                priority=2
            ),
            
            # PHASE 3: INTEGRATION & EXTERNAL SYSTEMS (Priority 3)
            
            # External Integrations
            "ConnectedApp": MetadataTypeConfig(
                name="Connected Apps",
                category=MetadataCategory.INTEGRATION,
                api_name="ConnectedApp",
                priority=3,
                requires_describe=True
            ),
            "ExternalDataSource": MetadataTypeConfig(
                name="External Data Sources",
                category=MetadataCategory.INTEGRATION,
                api_name="ExternalDataSource",
                priority=3,
                requires_describe=True
            ),
            "NamedCredential": MetadataTypeConfig(
                name="Named Credentials",
                category=MetadataCategory.INTEGRATION,
                api_name="NamedCredential",
                priority=3
            ),
            "RemoteSiteSetting": MetadataTypeConfig(
                name="Remote Site Settings",
                category=MetadataCategory.INTEGRATION,
                api_name="RemoteSiteSetting",
                priority=3
            ),
            
            # Custom UI Components
            "LightningComponentBundle": MetadataTypeConfig(
                name="Lightning Components",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="LightningComponentBundle",
                priority=3,
                requires_describe=True
            ),
            "AuraDefinitionBundle": MetadataTypeConfig(
                name="Aura Components",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="AuraDefinitionBundle",
                priority=3,
                requires_describe=True
            ),
            
            # PHASE 4: SPECIALIZED FEATURES (Priority 4)
            
            # Data Quality & Management
            "DuplicateRule": MetadataTypeConfig(
                name="Duplicate Rules",
                category=MetadataCategory.CORE_BUSINESS,
                api_name="DuplicateRule",
                priority=4
            ),
            "MatchingRules": MetadataTypeConfig(
                name="Matching Rules",
                category=MetadataCategory.CORE_BUSINESS,
                api_name="MatchingRules",
                priority=4,
                child_metadata=["MatchingRule"]
            ),
            
            # Process Builder & Advanced Automation
            "ProcessBuilder": MetadataTypeConfig(
                name="Process Builder",
                category=MetadataCategory.AUTOMATION,
                api_name="ProcessBuilder",
                priority=4
            ),
            
            # Service Cloud (if applicable)
            "Queue": MetadataTypeConfig(
                name="Queues",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="Queue",
                priority=4
            ),
            "ServiceChannel": MetadataTypeConfig(
                name="Service Channels",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="ServiceChannel",
                priority=4
            ),
            
            # PHASE 5: ADVANCED & SPECIALIZED (Priority 5)
            
            # Einstein/AI Features (if used)
            "AIApplication": MetadataTypeConfig(
                name="AI Applications",
                category=MetadataCategory.INTEGRATION,
                api_name="AIApplication",
                priority=5
            ),
            "MLPredictionDefinition": MetadataTypeConfig(
                name="ML Predictions",
                category=MetadataCategory.ANALYTICS,
                api_name="MLPredictionDefinition",
                priority=5
            ),
            
            # Community/Experience Cloud (if used)
            "Community": MetadataTypeConfig(
                name="Communities",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="Community",
                priority=5
            ),
            
            # Advanced Analytics
            "AnalyticsDashboard": MetadataTypeConfig(
                name="Analytics Dashboards",
                category=MetadataCategory.ANALYTICS,
                api_name="AnalyticsDashboard",
                priority=5
            ),
            
            # Email & Communication
            "EmailTemplate": MetadataTypeConfig(
                name="Email Templates",
                category=MetadataCategory.USER_EXPERIENCE,
                api_name="EmailTemplate",
                priority=5
            ),
            
            # Campaign Management (if using Marketing features)
            "CampaignInfluenceModel": MetadataTypeConfig(
                name="Campaign Influence Models",
                category=MetadataCategory.ANALYTICS,
                api_name="CampaignInfluenceModel",
                priority=5
            )
        }
    
    async def extract_all_metadata(self, priority_filter: int = 3) -> Dict[str, Any]:
        """
        Extract all metadata up to specified priority level.
        
        Args:
            priority_filter: Extract metadata with priority <= this value (1-5)
            
        Returns:
            Dictionary containing all extracted metadata organized by category
        """
        logger.info(f"Starting comprehensive metadata extraction (priority <= {priority_filter})")
        
        results = {
            "extraction_summary": {
                "started_at": datetime.now().isoformat(),
                "org_alias": self.org_alias,
                "priority_filter": priority_filter,
                "total_types": 0,
                "successful_extractions": 0,
                "failed_extractions": 0
            },
            "metadata_by_category": {},
            "extraction_details": {}
        }
        
        # Filter metadata types by priority
        target_types = {
            name: config for name, config in self.metadata_types.items()
            if config.priority <= priority_filter
        }
        
        results["extraction_summary"]["total_types"] = len(target_types)
        
        # Group by category for organized extraction
        by_category = {}
        for name, config in target_types.items():
            category = config.category.value
            if category not in by_category:
                by_category[category] = []
            by_category[category].append((name, config))
        
        # Extract metadata by category
        for category_name, metadata_list in by_category.items():
            logger.info(f"📊 Extracting {category_name} metadata...")
            category_results = []
            
            for metadata_name, config in metadata_list:
                try:
                    logger.info(f"  🔍 Extracting {config.name}...")
                    metadata_result = await self._extract_metadata_type(config)
                    category_results.append(metadata_result)
                    results["extraction_summary"]["successful_extractions"] += 1
                    
                except Exception as e:
                    logger.error(f"  ❌ Failed to extract {config.name}: {e}")
                    error_result = {
                        "metadata_type": metadata_name,
                        "error": str(e),
                        "status": "failed"
                    }
                    category_results.append(error_result)
                    results["extraction_summary"]["failed_extractions"] += 1
            
            results["metadata_by_category"][category_name] = category_results
        
        results["extraction_summary"]["completed_at"] = datetime.now().isoformat()
        logger.info(f"✅ Metadata extraction completed: {results['extraction_summary']['successful_extractions']}/{results['extraction_summary']['total_types']} successful")
        
        return results
    
    async def _extract_metadata_type(self, config: MetadataTypeConfig) -> Dict[str, Any]:
        """Extract a specific type of metadata."""
        try:
            # Special handling for Flows - get enhanced metadata with status
            if config.api_name == "Flow":
                return await self._extract_flow_metadata_with_status()
            
            # List all metadata of this type
            list_result = await self._list_metadata(config.api_name)
            
            result = {
                "metadata_type": config.api_name,
                "display_name": config.name,
                "category": config.category.value,
                "priority": config.priority,
                "count": len(list_result),
                "items": list_result,
                "extracted_at": datetime.now().isoformat(),
                "status": "success"
            }
            
            # If this type requires describe calls, get detailed info for each item
            if config.requires_describe and list_result:
                detailed_items = []
                # Limit to first 5 for performance and only for CustomObject
                limit = 5 if config.api_name == "CustomObject" else 3
                for item in list_result[:limit]:
                    try:
                        detail = await self._describe_metadata(config.api_name, item)
                        detailed_items.append(detail)
                    except Exception as e:
                        logger.warning(f"Failed to describe {config.api_name} {item}: {e}")
                        detailed_items.append({"name": item, "error": str(e), "type": config.api_name})
                
                result["detailed_items"] = detailed_items
                result["details_extracted"] = len(detailed_items)
                result["details_note"] = f"Limited to {limit} items for performance"
            
            return result
            
        except Exception as e:
            logger.error(f"Error extracting {config.api_name}: {e}")
            raise
    
    async def _extract_flow_metadata_with_status(self) -> Dict[str, Any]:
        """Extract flow metadata with enhanced information including active/inactive status."""
        try:
            logger.info("🔄 Extracting Flow metadata with status information...")
            
            # Query FlowDefinitionView to get real flow status
            cmd = [
                "sf", "data", "query",
                "--query", """SELECT Id, ApiName, Label, ActiveVersionId, ProcessType, Description, 
                             LastModifiedDate, LastModifiedBy, TriggerType, TriggerObjectOrEventLabel, 
                             TriggerObjectOrEventId, RecordTriggerType, ManageableState, NamespacePrefix, 
                             IsTemplate, Builder, ApiVersion FROM FlowDefinitionView""",
                "--target-org", self.org_alias,
                "--json"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                raise Exception(f"SF CLI query failed: {result.stderr}")
            
            data = json.loads(result.stdout)
            flow_records = data.get("result", {}).get("records", [])
            
            # Transform the records to include status
            enhanced_flows = []
            flow_names = []
            
            for record in flow_records:
                api_name = record.get("ApiName")
                if api_name:
                    flow_names.append(api_name)
                    
                    # Determine status from ActiveVersionId
                    status = "Active" if record.get("ActiveVersionId") else "Inactive"
                    
                    enhanced_flows.append({
                        "name": api_name,
                        "label": record.get("Label") or api_name,
                        "type": "Flow",
                        "status": status,
                        "process_type": record.get("ProcessType", "Unknown"),
                        "description": record.get("Description") or "No description",
                        "last_modified": record.get("LastModifiedDate"),
                        "last_modified_by": record.get("LastModifiedBy"),
                        "trigger_type": record.get("TriggerType"),
                        "triggering_object": record.get("TriggerObjectOrEventLabel"),
                        "triggering_object_id": record.get("TriggerObjectOrEventId"),
                        "record_trigger_type": record.get("RecordTriggerType"),
                        "manageable_state": record.get("ManageableState"),
                        "namespace_prefix": record.get("NamespacePrefix"),
                        "is_template": record.get("IsTemplate", False),
                        "builder": record.get("Builder"),
                        "api_version": record.get("ApiVersion"),
                        "active_version_id": record.get("ActiveVersionId"),
                        "flow_definition_id": record.get("Id")
                    })
            
            logger.info(f"✅ Found {len(flow_records)} flows ({len([f for f in enhanced_flows if f['status'] == 'Active'])} active, {len([f for f in enhanced_flows if f['status'] == 'Inactive'])} inactive)")
            
            return {
                "metadata_type": "Flow",
                "display_name": "Flows",
                "category": "automation",
                "priority": 1,
                "count": len(flow_names),
                "items": flow_names,  # Keep for compatibility
                "enhanced_items": enhanced_flows,  # New enhanced data
                "extracted_at": datetime.now().isoformat(),
                "status": "success",
                "enhancement": "includes_real_status"
            }
            
        except Exception as e:
            logger.error(f"Error extracting enhanced flow metadata: {e}")
            # Fallback to basic flow extraction
            return await self._extract_basic_flow_metadata()
    
    async def _extract_basic_flow_metadata(self) -> Dict[str, Any]:
        """Fallback method for basic flow extraction without status."""
        try:
            list_result = await self._list_metadata("Flow")
            
            return {
                "metadata_type": "Flow",
                "display_name": "Flows",
                "category": "automation",
                "priority": 1,
                "count": len(list_result),
                "items": list_result,
                "extracted_at": datetime.now().isoformat(),
                "status": "success",
                "enhancement": "basic_extraction_fallback"
            }
        except Exception as e:
            logger.error(f"Error in basic flow extraction: {e}")
            raise
    
    async def _list_metadata(self, metadata_type: str) -> List[str]:
        """List all items of a specific metadata type using correct SF CLI syntax."""
        try:
            cmd = [
                "sf", "org", "list", "metadata", 
                "--metadata-type", metadata_type,
                "--target-org", self.org_alias,
                "--json"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                raise Exception(f"SF CLI error: {result.stderr}")
            
            data = json.loads(result.stdout)
            
            # Extract metadata names from the result
            metadata_items = []
            if data.get("result") and isinstance(data["result"], list):
                for item in data["result"]:
                    if isinstance(item, dict) and "fullName" in item:
                        metadata_items.append(item["fullName"])
                    elif isinstance(item, str):
                        metadata_items.append(item)
            
            logger.info(f"Found {len(metadata_items)} {metadata_type} items")
            return metadata_items
            
        except Exception as e:
            logger.error(f"Error listing {metadata_type}: {e}")
            raise
    
    async def _describe_metadata(self, metadata_type: str, metadata_name: str) -> Dict[str, Any]:
        """Get detailed description of a specific metadata item using proper SF CLI commands."""
        try:
            # For different metadata types, we need different approaches
            if metadata_type == "CustomObject":
                # Use sobject describe for custom objects
                cmd = [
                    "sf", "sobject", "describe",
                    "--sobject", metadata_name,
                    "--target-org", self.org_alias,
                    "--json"
                ]
            elif metadata_type == "Flow":
                # Use project retrieve for flows (get the actual flow definition)
                logger.info(f"Flow details require project retrieve - skipping detailed describe for {metadata_name}")
                return {"name": metadata_name, "type": "Flow", "detailed_description_skipped": True}
            else:
                # For other types, we'll skip detailed description for now
                # The SF CLI doesn't have a universal "describe metadata" command
                logger.info(f"Detailed describe not implemented for {metadata_type} - skipping {metadata_name}")
                return {"name": metadata_name, "type": metadata_type, "detailed_description_skipped": True}
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise Exception(f"SF CLI error: {result.stderr}")
            
            data = json.loads(result.stdout)
            return data.get("result", {})
            
        except Exception as e:
            logger.warning(f"Could not get detailed description for {metadata_type}.{metadata_name}: {e}")
            # Return basic info instead of failing
            return {"name": metadata_name, "type": metadata_type, "description_error": str(e)}
    
    def get_metadata_overview(self) -> Dict[str, Any]:
        """Get an overview of all configured metadata types."""
        overview = {
            "total_types": len(self.metadata_types),
            "by_category": {},
            "by_priority": {},
            "types_list": []
        }
        
        # Group by category and priority
        for name, config in self.metadata_types.items():
            # By category
            category = config.category.value
            if category not in overview["by_category"]:
                overview["by_category"][category] = []
            overview["by_category"][category].append({
                "name": name,
                "display_name": config.name,
                "priority": config.priority
            })
            
            # By priority
            priority = config.priority
            if priority not in overview["by_priority"]:
                overview["by_priority"][priority] = []
            overview["by_priority"][priority].append({
                "name": name,
                "display_name": config.name,
                "category": category
            })
            
            # Full list
            overview["types_list"].append({
                "name": name,
                "display_name": config.name,
                "category": category,
                "priority": config.priority,
                "api_name": config.api_name
            })
        
        return overview

    async def extract_priority_metadata(self, priority: int = 2) -> Dict[str, Any]:
        """Quick extraction of high-priority metadata only."""
        logger.info(f"🚀 Quick extraction of priority {priority} metadata")
        return await self.extract_all_metadata(priority_filter=priority)