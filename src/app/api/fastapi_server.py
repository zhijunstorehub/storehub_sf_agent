import asyncio
import logging
import os
from datetime import datetime
from typing import List, Optional, Dict
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
# Look for .env file in project root
project_root = Path(__file__).parent.parent.parent.parent
env_path = project_root / ".env"
load_dotenv(env_path)

# Add the src directory to the path so we can import our modules
import os
import sys

# Get the project root and add src to path
project_root = Path(__file__).parent.parent.parent.parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

# Import our services
from app.db.supabase_service import SupabaseService

from app.services.enhanced_analysis_service import EnhancedAnalysisService
from app.services.salesforce_data_service import SalesforceDataService
from app.services.relationship_intelligence_service import RelationshipIntelligenceService
from app.services.comprehensive_metadata_service import ComprehensiveMetadataService
from app.extractor.metadata_extractor import MetadataExtractor
from app.services.salesforce_standard_fields_service import update_standard_fields_for_object
from services.salesforce_docs_extractor import SalesforceDocsExtractor
from salesforce.client import EnhancedSalesforceClient

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Salesforce Metadata Analysis API (Supabase)",
    description="API for managing and analyzing Salesforce metadata with Supabase backend",
    version="2.0.0"
)

# Add CORS middleware to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not all([SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY]):
    raise ValueError("Missing required Supabase environment variables")

# Default organization ID (updated after migration to salesforce_organizations)
DEFAULT_ORG_ID = "67b7a3b9-8cd7-49e1-b444-777c336ef90d"

# Pydantic models for API requests/responses
class MetadataRecord(BaseModel):
    id: Optional[str] = None
    organization_id: str
    object_name: str
    field_name: str
    field_label: Optional[str] = None
    field_type: Optional[str] = None
    data_type: Optional[str] = None
    is_custom: bool
    description: Optional[str] = None
    ai_description: Optional[str] = None
    source: Optional[str] = None
    confidence_score: Optional[float] = None
    needs_review: Optional[bool] = None
    analysis_status: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class UpdateDescriptionRequest(BaseModel):
    description: str
    confidence_score: Optional[float] = None

class ReanalyzeRequest(BaseModel):
    field_identifiers: List[dict]

class RetrieveObjectsRequest(BaseModel):
    object_names: List[str]

class AnalyzeFieldsRequest(BaseModel):
    field_ids: List[str]  # List of Supabase field IDs to analyze
    force_reanalysis: Optional[bool] = False  # Whether to re-analyze fields that already have descriptions

class AnalyzeFieldsByFilterRequest(BaseModel):
    object_name: Optional[str] = None  # Analyze all fields in a specific object
    field_type: Optional[str] = None   # Analyze fields of specific type (e.g., 'picklist', 'text')
    is_custom: Optional[bool] = None   # Analyze only custom fields (True) or standard fields (False)
    analysis_status: Optional[str] = None  # Analyze fields with specific status (e.g., 'pending', 'needs_review')
    limit: Optional[int] = 100         # Maximum number of fields to analyze
    force_reanalysis: Optional[bool] = False

class ContextualAnalysisRequest(BaseModel):
    field_ids: List[str]
    contextual_info: str
    force_reanalysis: Optional[bool] = True

class AIQueryRequest(BaseModel):
    query: str
    context: dict
    sessionId: str
    includeDataSamples: bool = False

class GlobalSearchRequest(BaseModel):
    search_term: str
    search_type: str = "fields"  # "fields", "objects", "all"
    limit: int = 50

class MetadataExtractionRequest(BaseModel):
    priority_level: int = 2  # 1-5, where 1 is highest priority
    categories: List[str] = None  # Optional: specific categories to extract

class DataAnalysisRequest(BaseModel):
    object_name: str
    include_field_analysis: bool = True
    include_data_quality: bool = True
    include_usage_patterns: bool = True

# Dependency to get Supabase service
def get_supabase_service():
    """Create a fresh Supabase service for each request."""
    return SupabaseService(
        supabase_url=SUPABASE_URL,
        supabase_key=SUPABASE_KEY,  # Use anon key for regular operations
        service_role_key=SUPABASE_SERVICE_KEY  # Use service role for admin operations
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint to verify the API is running."""
    return {
        "status": "healthy", 
        "service": "Salesforce Metadata Analysis API (Supabase)",
        "database": "Supabase PostgreSQL"
    }

@app.get("/api/analysis/summary")
async def get_analysis_summary(supabase: SupabaseService = Depends(get_supabase_service)):
    """Get a summary of the analysis status for all fields."""
    try:
        summary = supabase.get_analysis_summary(DEFAULT_ORG_ID)
        return summary
    except Exception as e:
        logger.error(f"Error getting analysis summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis summary")
    finally:
        supabase.close()


@app.get("/api/objects/summary")
async def get_objects_summary(supabase: SupabaseService = Depends(get_supabase_service)):
    """Get summary of all objects with field counts and review status."""
    try:
        summary = supabase.get_objects_summary(DEFAULT_ORG_ID)
        return summary
    except Exception as e:
        logger.error(f"Error getting objects summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve objects summary")
    finally:
        supabase.close()

@app.get("/api/flows")
async def get_flows(supabase: SupabaseService = Depends(get_supabase_service)):
    """Get all flows from the new salesforce_flows database table."""
    try:
        logger.info(f"🔍 Querying flows with organization_id: {DEFAULT_ORG_ID}")
        
        # Query the new salesforce_flows table
        result = supabase.client.table("salesforce_flows").select("*").eq("organization_id", DEFAULT_ORG_ID).execute()
        
        logger.info(f"📊 Database query result: {len(result.data) if result.data else 0} flows found")
        
        if not result.data:
            logger.warning(f"⚠️ No flows found for organization_id: {DEFAULT_ORG_ID}")
            return []
        
        # Transform to match expected format
        flows = []
        for flow_record in result.data:
            flows.append({
                "id": flow_record.get("id"),
                "name": flow_record.get("full_name", "").replace(".flow-meta", ""),
                "label": flow_record.get("display_name") or flow_record.get("full_name", ""),
                "type": flow_record.get("flow_type", "Flow"),
                "status": flow_record.get("status", "Unknown"),
                "process_type": flow_record.get("process_type"),
                "description": flow_record.get("description", "No description"),
                "trigger_type": flow_record.get("trigger_type"),
                "triggering_object": flow_record.get("triggering_object"),
                "is_active": flow_record.get("is_active", False),
                "last_modified": flow_record.get("extracted_at", "").split("T")[0] if flow_record.get("extracted_at") else "",
                "flow_id": flow_record.get("id")  # For navigation
            })
        
        logger.info(f"✅ Successfully retrieved and transformed {len(flows)} flows from salesforce_flows table")
        return flows
    except Exception as e:
        logger.error(f"❌ Error getting flows from database: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Failed to retrieve flows")
    finally:
        supabase.close()

@app.get("/api/metadata/flows")
async def get_flows_metadata(
    store_in_db: bool = True,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Get comprehensive flow metadata from Salesforce and optionally store in database."""
    try:
        metadata_service = ComprehensiveMetadataService(org_alias="sandbox")
        
        # Extract flow metadata specifically using the Flow config
        flow_config = metadata_service.metadata_types["Flow"]
        flow_results = await metadata_service._extract_metadata_type(flow_config)
        
        # Store in database if requested (and we have the new multiplatform service)
        stored_result = None
        if store_in_db:
            try:
                # TODO: Integrate with MultiPlatformSupabaseService once deployed
                # For now, just log that we would store it
                logger.info(f"Would store {len(flow_results.get('items', []))} flows in database")
                stored_result = {
                    "message": "Database storage pending multiplatform schema deployment",
                    "flow_count": len(flow_results.get('items', []))
                }
            except Exception as store_error:
                logger.warning(f"Could not store flows in database: {store_error}")
                stored_result = {"error": str(store_error)}
        
        response = {
            "success": True,
            "flows": flow_results,
            "timestamp": datetime.now().isoformat()
        }
        
        if stored_result:
            response["database_storage"] = stored_result
            
        return response
        
    except Exception as e:
        logger.error(f"Error extracting flow metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        supabase.close()

@app.get("/api/platforms")
async def get_platforms():
    """Get all configured platforms and their metadata support."""
    try:
        # For now, return mock data showing multi-platform capability
        platforms = [
            {
                "id": "salesforce-prod",
                "platform_type": "salesforce",
                "platform_name": "Salesforce Production",
                "is_connected": True,
                "is_active": True,
                "last_sync_at": datetime.now().isoformat(),
                "metadata_types": ["custom_object", "flow", "validation_rule", "apex_class", "layout", "profile"],
                "total_objects": 11,
                "total_metadata_items": 394
            },
            {
                "id": "chargebee-billing",
                "platform_type": "chargebee",
                "platform_name": "ChargeBee Billing",
                "is_connected": False,
                "is_active": True,
                "last_sync_at": None,
                "metadata_types": ["subscription_plan", "pricing_table", "coupon", "invoice_template"],
                "total_objects": 0,
                "total_metadata_items": 0
            },
            {
                "id": "bigquery-dw",
                "platform_type": "bigquery",
                "platform_name": "BigQuery Data Warehouse",
                "is_connected": False,
                "is_active": True,
                "last_sync_at": None,
                "metadata_types": ["table", "view", "query", "schema"],
                "total_objects": 0,
                "total_metadata_items": 0
            },
            {
                "id": "intercom-support",
                "platform_type": "intercom",
                "platform_name": "Intercom Support",
                "is_connected": False,
                "is_active": True,
                "last_sync_at": None,
                "metadata_types": ["contact_property", "workflow", "knowledge_base", "team"],
                "total_objects": 0,
                "total_metadata_items": 0
            }
        ]
        
        return {
            "success": True,
            "platforms": platforms,
            "total_platforms": len(platforms),
            "connected_platforms": len([p for p in platforms if p["is_connected"]]),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting platforms: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/org/info")
async def get_org_info():
    """Get Salesforce org information including name, ID, and connection status."""
    try:
        sf_client = EnhancedSalesforceClient()
        org_summary = sf_client.get_org_summary()
        
        # Extract relevant org information
        org_info = org_summary.get('org_info', {})
        
        # Determine if org is sandbox or production
        org_type_raw = org_info.get('OrganizationType', 'Unknown')
        instance_name = org_info.get('InstanceName', 'Unknown')
        
        # Check various indicators for sandbox
        is_sandbox = (
            'Sandbox' in org_type_raw or
            'sandbox' in instance_name.lower() or
            instance_name.lower().startswith('cs') or  # Customer Success instances are often sandbox
            '--c' in instance_name.lower()  # Common sandbox naming convention
        )
        
        org_type_display = "Sandbox" if is_sandbox else "Production"
        
        return {
            "connected": org_summary.get('connection_status', False),
            "org_name": org_info.get('Name', 'Unknown'),
            "org_id": org_info.get('Id', 'Unknown'),
            "org_type": org_type_display,
            "org_type_raw": org_type_raw,  # Keep original for debugging
            "instance_name": instance_name
        }
    except Exception as e:
        logger.error(f"Error getting org info: {e}")
        return {
            "connected": False,
            "org_name": "Unknown",
            "org_id": "Unknown", 
            "org_type": "Unknown",
            "instance_name": "Unknown"
        }

@app.get("/api/metadata/flows/{flow_name}")
async def get_flow_metadata_by_name(
    flow_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Retrieve enhanced metadata for a specific flow."""
    try:
        metadata_service = ComprehensiveMetadataService(org_alias="sandbox")
        flow_results = await metadata_service._extract_flow_metadata_with_status()
        
        # Find the specific flow
        enhanced_flows = flow_results.get('enhanced_items', [])
        target_flow = next((flow for flow in enhanced_flows if flow['name'] == flow_name), None)
        
        if not target_flow:
            raise HTTPException(status_code=404, detail=f"Flow '{flow_name}' not found")
        
        return {
            "success": True,
            "flow": target_flow,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving flow metadata for {flow_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve flow metadata")
    finally:
        supabase.close()

@app.get("/api/metadata/objects/{object_name}")
async def get_metadata_by_object(
    object_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Retrieve all metadata records for a specific object."""
    try:
        fields = supabase.get_fields_by_object(DEFAULT_ORG_ID, object_name)
        return fields
    except Exception as e:
        logger.error(f"Error retrieving metadata for object {object_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve object metadata")
    finally:
        supabase.close()

@app.get("/api/metadata/objects/{object_name}/fields/{field_name}")
async def get_metadata_by_field(
    object_name: str,
    field_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Retrieve metadata for a specific field."""
    try:
        field = supabase.get_field_by_name(DEFAULT_ORG_ID, object_name, field_name)
        if not field:
            raise HTTPException(status_code=404, detail=f"No metadata found for field: {object_name}.{field_name}")
        return field
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving metadata for field {object_name}.{field_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve field metadata")
    finally:
        supabase.close()

@app.get("/api/metadata/objects/{object_name}/fields/id/{field_id}")
async def get_metadata_by_field_id(
    object_name: str,
    field_id: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Retrieve metadata for a specific field by its ID."""
    try:
        field = supabase.get_field_by_id(field_id)
        if not field:
            raise HTTPException(status_code=404, detail=f"No metadata found for field ID: {field_id}")
        return field
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving metadata for field ID {field_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve field metadata")
    finally:
        supabase.close()


@app.put("/api/metadata/objects/{object_name}/fields/{field_name}")
async def update_field_description(
    object_name: str,
    field_name: str,
    update_request: UpdateDescriptionRequest,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Update the description and confidence score for a specific field."""
    try:
        success = supabase.update_field_description(
            org_id=DEFAULT_ORG_ID,
            object_name=object_name,
            field_name=field_name,
            new_description=update_request.description,
            confidence_score=update_request.confidence_score,
            changed_by="user",
            change_reason="Manual update via UI"
        )
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Field not found: {object_name}.{field_name}")
        
        return {"message": f"Successfully updated {object_name}.{field_name}"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating field {object_name}.{field_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update field description")
    finally:
        supabase.close()

@app.post("/api/metadata/objects/{object_name}/fields/{field_name}/reanalyze")
async def reanalyze_field(
    object_name: str,
    field_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Trigger reanalysis of a specific field."""
    try:
        # For now, just return the current field data
        # In a full implementation, you'd trigger AI analysis here
        field = supabase.get_field_by_name(DEFAULT_ORG_ID, object_name, field_name)
        if not field:
            raise HTTPException(status_code=404, detail=f"Field not found: {object_name}.{field_name}")
        
        return {"message": f"Reanalysis triggered for {object_name}.{field_name}", "field": field}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reanalyzing field {object_name}.{field_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to reanalyze field")
    finally:
        supabase.close()

@app.put("/api/metadata/objects/{object_name}/fields/{field_name}/approve")
async def approve_field_analysis(
    object_name: str,
    field_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Mark a field analysis as approved (no longer needs review)."""
    try:
        # Get current field
        field = supabase.get_field_by_name(DEFAULT_ORG_ID, object_name, field_name)
        if not field:
            raise HTTPException(status_code=404, detail=f"Field not found: {object_name}.{field_name}")
        
        # Update to mark as not needing review
        success = supabase.update_field_description(
            org_id=DEFAULT_ORG_ID,
            object_name=object_name,
            field_name=field_name,
            new_description=field.get('description', ''),
            confidence_score=10.0,  # Set high confidence when approved
            changed_by="user",
            change_reason="Analysis approved by user"
        )
        
        if success:
            return {"message": f"Field analysis approved for {object_name}.{field_name}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to approve field analysis")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving field analysis for {object_name}.{field_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to approve field analysis")
    finally:
        supabase.close()

@app.get("/api/metadata/objects/{object_name}/fields/{field_name}/history")
async def get_field_history(
    object_name: str,
    field_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Retrieve the change history for a specific field."""
    try:
        history = supabase.get_field_history(DEFAULT_ORG_ID, object_name, field_name)
        return {"field": f"{object_name}.{field_name}", "history": history}
    except Exception as e:
        logger.error(f"Error retrieving field history for {object_name}.{field_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve field history")
    finally:
        supabase.close()

@app.post("/api/metadata/objects/{object_name}/fields/{field_name}/revert/{history_id}")
async def revert_field_to_version(
    object_name: str,
    field_name: str,
    history_id: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Revert a field to a previous version based on history record."""
    try:
        success = supabase.revert_field_to_version(DEFAULT_ORG_ID, object_name, field_name, history_id)
        if success:
            # Return the updated field data
            updated_field = supabase.get_field_by_name(DEFAULT_ORG_ID, object_name, field_name)
            return {
                "message": f"Successfully reverted {object_name}.{field_name} to previous version",
                "field": updated_field
            }
        else:
            raise HTTPException(status_code=404, detail="Failed to revert field - history record not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reverting field {object_name}.{field_name} to history {history_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to revert field")
    finally:
        supabase.close()

@app.get("/api/metadata/review")
async def get_records_needing_review(supabase: SupabaseService = Depends(get_supabase_service)):
    """Get all metadata records that need manual review."""
    try:
        records = supabase.get_records_needing_review(DEFAULT_ORG_ID)
        return records
    except Exception as e:
        logger.error(f"Error retrieving records needing review: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve records needing review")
    finally:
        supabase.close()

@app.post("/api/reanalyze")
async def reanalyze_fields(
    request: ReanalyzeRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Trigger reanalysis of multiple fields."""
    try:
        # For now, just return success
        # In a full implementation, you'd queue the fields for AI analysis
        return {
            "message": f"Reanalysis queued for {len(request.field_identifiers)} fields",
            "status": "queued"
        }
    except Exception as e:
        logger.error(f"Error queueing reanalysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to queue reanalysis")
    finally:
        supabase.close()

# Salesforce object retrieval endpoints (for compatibility)
@app.get("/api/salesforce/objects")
async def get_salesforce_objects():
    """Get list of available Salesforce objects."""
    # This would typically come from Salesforce API
    # For now, return the objects we have in our database
    common_objects = [
        "Account", "Contact", "Lead", "Opportunity", "Quote", "QuoteLineItem",
        "Order", "OrderItem", "Product2", "Pricebook2", "Case", "Campaign",
        "Contract", "Asset", "User", "UserRole", "Profile", "Permission", 
        "Task", "Event", "Onboarding_Trainer__c"
    ]
    return {"objects": common_objects}

@app.post("/api/salesforce/retrieve")
async def retrieve_salesforce_objects(
    request: RetrieveObjectsRequest,
    background_tasks: BackgroundTasks
):
    """Retrieve metadata for specified Salesforce objects."""
    try:
        # Add background task to extract metadata
        background_tasks.add_task(
            extract_objects_metadata,
            request.object_names
        )
        
        return {
            "message": f"Metadata extraction queued for {len(request.object_names)} objects",
            "status": "queued",
            "objects": request.object_names
        }
    except Exception as e:
        logger.error(f"Error queueing object retrieval: {e}")
        raise HTTPException(status_code=500, detail="Failed to queue object retrieval")

async def extract_objects_metadata(object_names: List[str]):
    """Background task to extract metadata for specified objects."""
    try:
        logger.info(f"Starting metadata extraction for objects: {', '.join(object_names)}")
        
        # Initialize services
        extractor = MetadataExtractor(org_alias='sandbox')
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_service_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
        
        if not supabase_url or not supabase_service_key:
            logger.error("Missing Supabase environment variables")
            return
            
        supabase_service = SupabaseService(
            supabase_url=supabase_url,
            supabase_key=supabase_service_key,
            service_role_key=supabase_service_key
        )
        
        # Process each object
        for object_name in object_names:
            try:
                logger.info(f"Extracting metadata for {object_name}")
                
                # Get object metadata from Salesforce
                sobject_details = extractor.describe_sobject(object_name)
                fields = sobject_details.get('fields', [])
                
                if not fields:
                    logger.warning(f"No fields found for {object_name}")
                    continue
                
                logger.info(f"Found {len(fields)} fields for {object_name}")
                
                # Process each field
                fields_processed = 0
                for field in fields:
                    try:
                        # Prepare field record for Supabase
                        field_record = {
                            'object_name': object_name,
                            'field_name': field.get('name', ''),
                            'field_label': field.get('label', ''),
                            'field_type': field.get('type', ''),
                            'is_custom': field.get('custom', False),
                            'description': field.get('inlineHelpText', ''),
                            'ai_description': None,
                            'confidence_score': None,
                            'analysis_status': 'pending',
                            'source': 'salesforce_api',
                            'enhanced_metadata': {
                                'help_text': field.get('inlineHelpText', ''),
                                'is_required': not field.get('nillable', True),
                                'is_unique': field.get('unique', False),
                                'encrypted': field.get('encrypted', False),
                                'external_id': field.get('externalId', False),
                                'calculated': bool(field.get('calculatedFormula')),
                                'auto_number': field.get('autoNumber', False),
                                'length': field.get('length'),
                                'precision': field.get('precision'),
                                'scale': field.get('scale'),
                                'default_value': field.get('defaultValue'),
                                'relationship_name': field.get('relationshipName', ''),
                                'reference_to': field.get('referenceTo', []),
                                'cascade_delete': field.get('cascadeDelete', False),
                                'restricted_delete': field.get('restrictedDelete', False),
                                'picklist_values': field.get('picklistValues', []) if field.get('picklistValues') else None,
                                'controlling_field_name': field.get('controllerName', ''),
                                'dependent_picklist': bool(field.get('dependentPicklist', False)),
                                'restricted_picklist': field.get('restrictedPicklist', False)
                            }
                        }
                        
                        # Insert field into Supabase
                        result = supabase_service.upsert_salesforce_field(DEFAULT_ORG_ID, field_record)
                        if result:
                            fields_processed += 1
                            
                    except Exception as e:
                        logger.error(f"Error processing field {field.get('name', 'unknown')} in {object_name}: {e}")
                
                logger.info(f"✅ Successfully processed {object_name}: {fields_processed}/{len(fields)} fields")
                
            except Exception as e:
                logger.error(f"❌ Error extracting metadata for {object_name}: {e}")
        
        logger.info(f"🎉 Metadata extraction completed for {len(object_names)} objects")
        
    except Exception as e:
        logger.error(f"❌ Critical error in metadata extraction: {e}")

# New Supabase-specific endpoints
@app.get("/api/supabase/organizations")
async def get_organizations(supabase: SupabaseService = Depends(get_supabase_service)):
    """Get all organizations."""
    try:
        # Get actual organizations from the new salesforce_organizations table
        result = supabase.client.table("salesforce_organizations").select("*").execute()
        return result.data or []
    except Exception as e:
        logger.error(f"Error retrieving organizations: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve organizations")
    finally:
        supabase.close()

@app.get("/api/supabase/search")
async def search_fields(
    q: str,
    limit: int = 50,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Search fields using full-text search."""
    try:
        results = supabase.search_fields_fulltext(DEFAULT_ORG_ID, q, limit)
        return {"query": q, "results": results}
    except Exception as e:
        logger.error(f"Error searching fields: {e}")
        raise HTTPException(status_code=500, detail="Failed to search fields")
    finally:
        supabase.close()

# Field Analysis Endpoints
@app.post("/api/analyze/fields")
async def analyze_specific_fields(
    request: AnalyzeFieldsRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Analyze specific fields by their Supabase IDs using the job queue."""
    return await create_analysis_job(request, background_tasks, supabase)

@app.post("/api/analyze/fields/batch")
async def analyze_fields_batch(
    request: AnalyzeFieldsByFilterRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Analyze fields in batches for cost efficiency - processes multiple fields per AI request."""
    try:
        # Validate that Google API key is available
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key or google_api_key == 'your_google_api_key_here':
            raise HTTPException(status_code=400, detail="GOOGLE_API_KEY not configured in environment")
        
        # Build query based on filters
        client = supabase.admin_client if supabase.admin_client else supabase.client
        query = client.table('salesforce_fields').select('*')
        
        if request.object_name:
            query = query.eq('object_name', request.object_name)
        if request.field_type:
            query = query.eq('field_type', request.field_type)
        if request.is_custom is not None:
            query = query.eq('is_custom', request.is_custom)
        if request.analysis_status:
            query = query.eq('analysis_status', request.analysis_status)
        else:
            # Default: only analyze fields that need analysis
            query = query.is_('ai_description', 'null')
        
        query = query.limit(request.limit or 100)
        result = query.execute()
        
        # Filter fields that need analysis
        fields_to_analyze = []
        for field_record in result.data:
            if (request.force_reanalysis or 
                not field_record.get('ai_description') or 
                field_record.get('analysis_status') in ['pending', 'needs_review']):
                fields_to_analyze.append(field_record)
        
        if not fields_to_analyze:
            return {
                "message": "No fields matching criteria need analysis",
                "analyzed_count": 0,
                "total_found": len(result.data),
                "status": "completed"
            }
        
        # Queue batch analysis (different from individual analysis)
        background_tasks.add_task(
            analyze_fields_batch_background,
            fields_to_analyze,
            google_api_key,
            supabase
        )
        
        logger.info(f"✅ Queued batch analysis for {len(fields_to_analyze)} fields")
        
        return {
            "message": f"Batch analysis queued for {len(fields_to_analyze)} fields",
            "analyzed_count": len(fields_to_analyze),
            "total_found": len(result.data),
            "batch_mode": True,
            "estimated_requests": max(1, len(fields_to_analyze) // 10),  # ~10 fields per batch
            "status": "processing"
        }
        
    except Exception as e:
        logger.error(f"Error in batch analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")
    finally:
        supabase.close()


@app.post("/api/analyze/fields/by-filter")
async def analyze_fields_by_filter(
    request: AnalyzeFieldsByFilterRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Analyze fields matching specific criteria using Google AI."""
    try:
        # Validate that Google API key is available
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key or google_api_key == 'your_google_api_key_here':
            raise HTTPException(status_code=400, detail="GOOGLE_API_KEY not configured in environment")
        
        # Build query based on filters
        # Use admin client to bypass RLS policies for read operations
        client = supabase.admin_client if supabase.admin_client else supabase.client
        query = client.table('salesforce_fields').select('*')
        
        if request.object_name:
            query = query.eq('object_name', request.object_name)
        if request.field_type:
            query = query.eq('field_type', request.field_type)
        if request.is_custom is not None:
            query = query.eq('is_custom', request.is_custom)
        if request.analysis_status:
            query = query.eq('analysis_status', request.analysis_status)
        
        query = query.limit(request.limit)
        result = query.execute()
        
        # Filter fields that need analysis
        fields_to_analyze = []
        for field_record in result.data:
            if (request.force_reanalysis or 
                not field_record.get('ai_description') or 
                field_record.get('analysis_status') in ['pending', 'needs_review']):
                fields_to_analyze.append(field_record)
        
        if not fields_to_analyze:
            return {
                "message": "No fields matching criteria need analysis",
                "analyzed_count": 0,
                "total_found": len(result.data),
                "status": "completed"
            }
        
        # TODO: Implement background analysis for fields
        # background_tasks.add_task(
        #     analyze_fields_background,
        #     fields_to_analyze,
        #     google_api_key,
        #     supabase
        # )
        
        return {
            "message": f"Analysis queued for {len(fields_to_analyze)} fields",
            "analyzed_count": len(fields_to_analyze),
            "total_found": len(result.data),
            "status": "queued",
            "filters_applied": {
                "object_name": request.object_name,
                "field_type": request.field_type,
                "is_custom": request.is_custom,
                "analysis_status": request.analysis_status
            }
        }
        
    except Exception as e:
        logger.error(f"Error queueing filtered field analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to queue field analysis")
    finally:
        supabase.close()

@app.get("/api/analyze/status/{field_id}")
async def get_field_analysis_status(
    field_id: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Get the analysis status of a specific field."""
    try:
        result = supabase.client.table('salesforce_fields').select(
            'id,field_name,object_name,ai_description,analysis_status,confidence_score,updated_at'
        ).eq('id', field_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Field not found")
        
        field = result.data[0]
        return {
            "field_id": field['id'],
            "field_name": field['field_name'],
            "object_name": field['object_name'],
            "has_ai_description": bool(field.get('ai_description')),
            "analysis_status": field.get('analysis_status'),
            "confidence_score": field.get('confidence_score'),
            "last_updated": field.get('updated_at'),
            "synced_to_supabase": True  # If we can retrieve it, it's synced
        }
        
    except Exception as e:
        logger.error(f"Error getting field analysis status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get field status")
    finally:
        supabase.close()

# Enhanced Analysis Endpoints

@app.post("/api/analyze/enhanced/fields/by-filter")
async def analyze_fields_enhanced(
    request: AnalyzeFieldsRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Enhanced field analysis with intelligent model selection and better confidence scoring."""
    try:
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")

        # Build query with filters
        query = supabase.client.table('salesforce_fields').select('*')
        
        if request.object_name:
            query = query.eq('object_name', request.object_name)
        if request.field_type:
            query = query.eq('field_type', request.field_type)
        if request.is_custom is not None:
            query = query.eq('is_custom', request.is_custom)
        if request.analysis_status:
            query = query.eq('analysis_status', request.analysis_status)
        
        query = query.limit(request.limit)
        result = query.execute()
        
        # Filter fields that need analysis
        fields_to_analyze = []
        for field_record in result.data:
            if (request.force_reanalysis or 
                not field_record.get('ai_description') or 
                field_record.get('analysis_status') in ['pending', 'needs_review']):
                fields_to_analyze.append(field_record)
        
        if not fields_to_analyze:
            return {
                "message": "No fields matching criteria need enhanced analysis",
                "analyzed_count": 0,
                "total_found": len(result.data),
                "status": "completed"
            }
        
        # Queue enhanced background analysis
        background_tasks.add_task(
            analyze_fields_enhanced_background,
            fields_to_analyze,
            google_api_key,
            supabase
        )
        
        return {
            "message": f"Enhanced analysis queued for {len(fields_to_analyze)} fields",
            "analyzed_count": len(fields_to_analyze),
            "total_found": len(result.data),
            "status": "queued",
            "analysis_type": "enhanced",
            "filters_applied": {
                "object_name": request.object_name,
                "field_type": request.field_type,
                "is_custom": request.is_custom,
                "analysis_status": request.analysis_status
            }
        }
        
    except Exception as e:
        logger.error(f"Error queueing enhanced field analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to queue enhanced analysis")
    finally:
        supabase.close()

@app.get("/api/analyze/quota/status")
async def get_quota_status():
    """Get current API quota usage status."""
    try:
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key:
            return {"error": "Google API key not configured"}
            
        # Create a temporary service to check quota
        enhanced_service = EnhancedAnalysisService(api_key=google_api_key)
        quota_info = enhanced_service.get_quota_status()
        
        return {
            "quota_status": quota_info,
            "recommendations": {
                "usage_level": "high" if quota_info["percentage_used"] > 80 else "medium" if quota_info["percentage_used"] > 50 else "low",
                "suggested_action": "Consider using batch analysis" if quota_info["percentage_used"] > 70 else "Normal usage OK"
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting quota status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get quota status")

@app.post("/api/analyze/smart-reanalysis/{field_id}")
async def smart_reanalysis_field(
    field_id: str,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Smart re-analysis for fields with high confidence but potentially inaccurate descriptions."""
    try:
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")

        # Get the specific field
        result = supabase.client.table('salesforce_fields').select('*').eq('id', field_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Field not found")
            
        field = result.data[0]
        
        # Check if this field has high confidence but might need review
        confidence = field.get('confidence_score', 0)
        if confidence < 7.0:
            return {
                "message": "Field already flagged for review (confidence < 7.0)",
                "field_id": field_id,
                "current_confidence": confidence,
                "action_taken": "none"
            }
        
        # Queue enhanced re-analysis with context
        background_tasks.add_task(
            analyze_single_field_enhanced_background,
            field,
            google_api_key,
            supabase,
            force_context_analysis=True
        )
        
        return {
            "message": f"Smart re-analysis queued for {field['object_name']}.{field['field_name']}",
            "field_id": field_id,
            "current_confidence": confidence,
            "analysis_type": "enhanced_context_aware",
            "action_taken": "queued_for_reanalysis"
        }
        
    except Exception as e:
        logger.error(f"Error queueing smart re-analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to queue smart re-analysis")
    finally:
        supabase.close()

# Field Description Management Endpoints

@app.patch("/api/fields/{field_id}/description")
async def update_field_description(
    field_id: str,
    request_data: dict,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Update a field's AI description manually."""
    try:
        logger.info(f"Updating field description for field_id: {field_id}")
        logger.info(f"Request data: {request_data}")
        
        # Validate request data
        ai_description = request_data.get('ai_description', '').strip()
        if not ai_description:
            raise HTTPException(status_code=400, detail="Description cannot be empty")
        
        source = request_data.get('source', 'Manual-Edit')
        confidence_score = request_data.get('confidence_score', 10.0)
        
        logger.info(f"Processed values - description length: {len(ai_description)}, source: {source}, confidence: {confidence_score}")
        
        # Map source to valid enum value
        mapped_source = supabase._map_source(source)
        logger.info(f"Mapped source '{source}' to '{mapped_source}'")
        
        # Prepare update data according to Supabase documentation patterns
        update_data = {
            'ai_description': ai_description,
            'source': mapped_source,
            'confidence_score': float(confidence_score),
            'analysis_status': 'completed',
            'needs_review': False,
            'updated_at': datetime.now().isoformat()
        }
        
        logger.info(f"Update data prepared: {update_data}")
        
        # Use service role client for write operations (bypasses RLS)
        # This follows the pattern from Supabase documentation for admin operations
        client = supabase.admin_client if supabase.admin_client else supabase.client
        logger.info(f"Using client: {'admin_client' if supabase.admin_client else 'regular_client'}")
        
        # Execute update using proper Supabase pattern: .update().eq().execute()
        logger.info(f"Executing update for field_id: {field_id}")
        result = client.table('salesforce_fields').update(update_data).eq('id', field_id).execute()
        
        logger.info(f"Supabase response: {result}")
        
        if not result.data:
            logger.error(f"No data returned from update - field not found: {field_id}")
            raise HTTPException(status_code=404, detail=f"Field not found with ID: {field_id}")
        
        updated_field = result.data[0]
        logger.info(f"Successfully updated field: {updated_field.get('object_name', 'unknown')}.{updated_field.get('field_name', 'unknown')}")
        
        response = {
            "message": f"Description updated for {updated_field.get('object_name', 'unknown')}.{updated_field.get('field_name', 'unknown')}",
            "field_id": field_id,
            "updated_description": ai_description,
            "source": mapped_source,
            "confidence_score": confidence_score,
            "success": True
        }
        
        logger.info(f"Returning success response: {response}")
        return response
        
    except HTTPException as he:
        # Re-raise HTTP exceptions (like 404, 400)
        logger.error(f"HTTP exception in update_field_description: {he.detail}")
        raise he
    except Exception as e:
        # Log the full exception details for debugging
        logger.error(f"Unexpected error updating field description for {field_id}: {str(e)}")
        logger.error(f"Exception type: {type(e).__name__}")
        logger.error(f"Exception details: {e}")
        
        # Import traceback for detailed error logging
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        
        # Return detailed error information
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to update description: {str(e)}"
        )
    finally:
        # Proper client cleanup as mentioned in Supabase documentation
        try:
            if hasattr(supabase, 'close'):
                supabase.close()
        except Exception as cleanup_error:
            logger.warning(f"Error during cleanup: {cleanup_error}")

@app.post("/api/sync/supabase/{object_name}")
async def sync_object_to_supabase(
    object_name: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Manually sync all field descriptions for an object to Supabase."""
    try:
        # Get all fields for the object
        result = supabase.client.table('salesforce_fields').select('*').eq('object_name', object_name).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail=f"No fields found for object {object_name}")
        
        synced_count = 0
        updated_fields = []
        
        # Process each field
        for field in result.data:
            # Check if field has description that needs syncing
            if field.get('ai_description'):
                # Update timestamp to mark as synced
                sync_data = {
                    'updated_at': datetime.now().isoformat(),
                    'analysis_status': field.get('analysis_status', 'completed')
                }
                
                # If field doesn't have a source, mark it as synced
                if not field.get('source'):
                    sync_data['source'] = 'Synced-Manual'
                
                update_result = supabase.client.table('salesforce_fields').update(sync_data).eq('id', field['id']).execute()
                
                if update_result.data:
                    synced_count += 1
                    updated_fields.append(field['field_name'])
        
        logger.info(f"Synced {synced_count} fields for {object_name} to Supabase")
        
        return {
            "message": f"Successfully synced {object_name} fields to Supabase",
            "object_name": object_name,
            "synced_count": synced_count,
            "total_fields": len(result.data),
            "updated_fields": updated_fields[:10],  # Show first 10 for brevity
            "sync_timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error syncing {object_name} to Supabase: {e}")
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail="Failed to sync to Supabase")
    finally:
        supabase.close()

@app.post("/api/analyze/contextual/fields")
async def analyze_fields_with_context(
    request: ContextualAnalysisRequest,
    background_tasks: BackgroundTasks,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Analyze specific fields with user-provided contextual information."""
    try:
        google_api_key = os.getenv('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")

        if not request.field_ids:
            raise HTTPException(status_code=400, detail="No field IDs provided")
        
        # Context is now optional - removed validation requirement

        # Get the selected fields from the database
        # Use admin client to bypass RLS policies for read operations
        client = supabase.admin_client if supabase.admin_client else supabase.client
        query = client.table('salesforce_fields').select('*').in_('id', request.field_ids)
        result = query.execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="No fields found for the provided IDs")
        
        fields_to_analyze = result.data
        
        # Create an analysis job for tracking
        job_data = {
            "organization_id": DEFAULT_ORG_ID,
            "job_type": "contextual_analysis",
            "status": "pending",
            "target_fields": {"field_ids": request.field_ids},
            "total_items": len(request.field_ids),
            "processed_items": 0,
            "failed_items": 0,
            "config": {"has_context": bool(request.contextual_info.strip())}
        }
        
        # Create admin client to insert job
        from supabase import create_client
        admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        job_result = admin_client.table('analysis_jobs').insert(job_data).execute()
        
        if not job_result.data:
            raise HTTPException(status_code=500, detail="Failed to create analysis job")
            
        job_id = job_result.data[0]['id']
        
        # Queue contextual background analysis with job tracking
        background_tasks.add_task(
            analyze_fields_contextual_background,
            fields_to_analyze,
            request.contextual_info.strip(),
            google_api_key,
            supabase,
            job_id
        )
        
        logger.info(f"✅ Queued contextual analysis for {len(fields_to_analyze)} fields with context: {request.contextual_info[:100]}...")
        
        return {
            "job_id": job_id,
            "message": f"Contextual analysis queued for {len(fields_to_analyze)} fields",
            "analyzed_count": len(fields_to_analyze),
            "contextual_info": request.contextual_info[:100] + ("..." if len(request.contextual_info) > 100 else ""),
            "status": "queued"
        }
        
    except Exception as e:
        logger.error(f"Error queueing contextual analysis: {e}")
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail="Failed to queue contextual analysis")
    finally:
        supabase.close()

@app.post("/api/analysis-jobs")
async def create_analysis_job(
    request: AnalyzeFieldsRequest,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Create a new analysis job for the specified field IDs."""
    try:
        # Validate that field_ids is not empty
        if not request.field_ids:
            raise HTTPException(status_code=400, detail="field_ids cannot be empty")
        
        # Create a new analysis job record
        job_data = {
            "organization_id": DEFAULT_ORG_ID,
            "job_type": "field_analysis",
            "status": "pending",
            "target_fields": {"field_ids": request.field_ids},
            "total_items": len(request.field_ids),
            "processed_items": 0,
            "failed_items": 0
        }
        
        # Insert into analysis_jobs table using service role for admin operations
        # Create admin client with service role key to bypass RLS
        from supabase import create_client
        admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        result = admin_client.table('analysis_jobs').insert(job_data).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create analysis job")
            
        job_id = result.data[0]['id']
        
        # Start background analysis
        google_api_key = os.getenv("GOOGLE_API_KEY")
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google AI API key not configured")
        
        # Get field data for analysis
        fields_response = supabase.client.table('salesforce_fields').select('*').in_('id', request.field_ids).execute()
        
        if fields_response.data:
            # Start background analysis with job tracking
            asyncio.create_task(analyze_fields_enhanced_background(
                fields_response.data, 
                google_api_key, 
                supabase,
                job_id
            ))
        
        return {
            "job_id": job_id,
            "message": f"Analysis job created for {len(request.field_ids)} fields",
            "status": "pending",
            "field_count": len(request.field_ids)
        }
        
    except Exception as e:
        logger.error(f"Error creating analysis job: {e}")
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail="Failed to create analysis job")
    finally:
        supabase.close()

@app.get("/api/analysis-jobs")
async def list_analysis_jobs(
    limit: int = 50,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """List all analysis jobs with their status."""
    try:
        # Use admin client to bypass RLS for read operations
        from supabase import create_client
        admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        
        jobs = admin_client.table('analysis_jobs').select('*').eq('organization_id', DEFAULT_ORG_ID).order('created_at', desc=True).limit(limit).execute()
        return jobs.data
    except Exception as e:
        logger.error(f"Error listing analysis jobs: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis jobs")
    finally:
        supabase.close()

@app.get("/api/analysis-jobs/{job_id}")
async def get_analysis_job(
    job_id: str,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Get the status of a specific analysis job."""
    try:
        job = supabase.client.table('analysis_jobs').select('*').eq('id', job_id).execute()
        if not job.data:
            raise HTTPException(status_code=404, detail="Analysis job not found")
        return job.data[0]
    except Exception as e:
        logger.error(f"Error getting analysis job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis job")
    finally:
        supabase.close()

async def analyze_fields_enhanced_background(fields: List[dict], api_key: str, supabase_service: SupabaseService, job_id: str = None):
    """Enhanced background task to analyze fields with intelligent model selection and batch updates."""
    logger.info(f"🧠 Starting enhanced analysis of {len(fields)} fields... (Job ID: {job_id})")
    
    # Create admin client for job updates
    from supabase import create_client
    admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY) if job_id else None
    
    try:
        # Update job status to in_progress
        if job_id and admin_client:
            admin_client.table('analysis_jobs').update({
                'status': 'in_progress',
                'started_at': 'now()'
            }).eq('id', job_id).execute()
            logger.info(f"📝 Updated job {job_id} status to in_progress")
        
        # Initialize enhanced analysis service
        enhanced_service = EnhancedAnalysisService(api_key=api_key)
        analyzed_count = 0
        failed_count = 0
        batch_updates = []
        batch_size = 25  # Process in batches for better performance
        
        for field in fields:
            try:
                logger.info(f"🔍 Enhanced analyzing {field['object_name']}.{field['field_name']}")
                
                # Create field metadata for analysis service
                field_metadata = {
                    'name': field['field_name'],
                    'label': field.get('field_label', ''),
                    'type': field.get('field_type', ''),
                    'custom': field.get('is_custom', False),
                    'inlineHelpText': field.get('description', '')
                }
                
                # Analyze the field with enhanced service
                analysis_result = enhanced_service.analyze_field(field_metadata, field['object_name'])
                
                # Prepare update data for batch operation
                update_data = {
                    'ai_description': analysis_result.get('description'),
                    'confidence_score': analysis_result.get('confidence_score'),
                    'analysis_status': 'needs_review' if analysis_result.get('needs_review') else 'completed',
                    'source': analysis_result.get('source', 'Enhanced-Gemini')
                }
                
                # Add enhanced fields if available
                assumptions = analysis_result.get('assumptions_made', [])
                uncertainty = analysis_result.get('uncertainty_notes', '')
                
                if assumptions:
                    update_data['help_text'] = f"Assumptions: {', '.join(assumptions)}"
                if uncertainty:
                    current_help = update_data.get('help_text', '')
                    update_data['help_text'] = f"{current_help}\nUncertainty: {uncertainty}".strip()
                
                # Add to batch updates
                batch_updates.append({
                    'field_id': field['id'],
                    'data': update_data
                })
                analyzed_count += 1
                
                logger.info(f"✅ Enhanced analysis complete for {field['object_name']}.{field['field_name']} - Confidence: {analysis_result.get('confidence_score')} - Assumptions: {len(assumptions)}")
                
                # Update job progress periodically
                if job_id and admin_client and (analyzed_count + failed_count) % 5 == 0:
                    try:
                        admin_client.table('analysis_jobs').update({
                            'processed_items': analyzed_count + failed_count,
                            'failed_items': failed_count
                        }).eq('id', job_id).execute()
                    except Exception as job_error:
                        logger.error(f"Failed to update job progress: {job_error}")
                
                # Process batch when it reaches the batch size
                if len(batch_updates) >= batch_size:
                    logger.info(f"📦 Processing batch of {len(batch_updates)} updates...")
                    supabase_service.batch_update_field_descriptions(DEFAULT_ORG_ID, batch_updates)
                    batch_updates = []
                
            except Exception as e:
                logger.error(f"❌ Error in enhanced analysis {field['object_name']}.{field['field_name']}: {e}")
                failed_count += 1
                
                # Add error to batch updates
                error_data = {
                    'analysis_status': 'failed',
                    'ai_description': f"Enhanced analysis failed: {str(e)}",
                    'confidence_score': 0.0,
                    'source': 'Enhanced-Error'
                }
                batch_updates.append({
                    'field_id': field['id'],
                    'data': error_data
                })
                
                # Update job progress
                if job_id and admin_client:
                    try:
                        admin_client.table('analysis_jobs').update({
                            'processed_items': analyzed_count + failed_count,
                            'failed_items': failed_count
                        }).eq('id', job_id).execute()
                    except Exception as job_error:
                        logger.error(f"Failed to update job progress: {job_error}")
        
        # Process any remaining updates in the final batch
        if batch_updates:
            logger.info(f"📦 Processing final batch of {len(batch_updates)} updates...")
            supabase_service.batch_update_field_descriptions(DEFAULT_ORG_ID, batch_updates)
        
        # Log quota status after batch
        quota_status = enhanced_service.get_quota_status()
        logger.info(f"🎉 Enhanced analysis completed: {analyzed_count}/{len(fields)} fields analyzed")
        logger.info(f"📊 Quota usage: {quota_status['requests_used']}/{quota_status['quota_limit']} ({quota_status['percentage_used']:.1f}%)")
        
        # Update job to completed
        if job_id and admin_client:
            try:
                final_status = 'completed' if failed_count == 0 else 'completed_with_errors'
                admin_client.table('analysis_jobs').update({
                    'status': final_status,
                    'processed_items': analyzed_count + failed_count,
                    'failed_items': failed_count,
                    'completed_at': 'now()',
                    'results': {
                        'analyzed_count': analyzed_count,
                        'failed_count': failed_count,
                        'total_fields': len(fields),
                        'quota_usage': quota_status
                    }
                }).eq('id', job_id).execute()
                logger.info(f"📝 Updated job {job_id} status to {final_status}")
            except Exception as job_error:
                logger.error(f"Failed to update job completion: {job_error}")
        
    except Exception as e:
        logger.error(f"💥 Enhanced background analysis failed: {e}")
        
        # Update job to failed
        if job_id and admin_client:
            try:
                admin_client.table('analysis_jobs').update({
                    'status': 'failed',
                    'error_message': str(e),
                    'completed_at': 'now()'
                }).eq('id', job_id).execute()
                logger.info(f"📝 Updated job {job_id} status to failed")
            except Exception as job_error:
                logger.error(f"Failed to update job error status: {job_error}")
                
    finally:
        supabase_service.close()

async def analyze_single_field_enhanced_background(field: dict, api_key: str, supabase_service: SupabaseService, force_context_analysis: bool = False):
    """Enhanced background task for single field re-analysis with additional context."""
    logger.info(f"🔍 Smart re-analysis for {field['object_name']}.{field['field_name']}")
    
    try:
        enhanced_service = EnhancedAnalysisService(api_key=api_key)
        
        # Create field metadata
        field_metadata = {
            'name': field['field_name'],
            'label': field.get('field_label', ''),
            'type': field.get('field_type', ''),
            'custom': field.get('is_custom', False),
            'inlineHelpText': field.get('description', '')
        }
        
        # Force complex analysis for smart re-analysis
        analysis_result = enhanced_service.analyze_field(field_metadata, field['object_name'])
        
        # Compare with previous analysis
        old_confidence = field.get('confidence_score', 0)
        new_confidence = analysis_result.get('confidence_score', 0)
        
        update_data = {
            'ai_description': analysis_result.get('description'),
            'confidence_score': new_confidence,
            'analysis_status': 'needs_review' if analysis_result.get('needs_review') else 'completed',
            'source': f"Enhanced-Reanalysis",
            'updated_at': datetime.now().isoformat()
        }
        
        # Add re-analysis metadata
        assumptions = analysis_result.get('assumptions_made', [])
        uncertainty = analysis_result.get('uncertainty_notes', '')
        reanalysis_notes = f"Re-analyzed: confidence changed from {old_confidence} to {new_confidence}"
        
        if assumptions:
            reanalysis_notes += f"\nAssumptions: {', '.join(assumptions)}"
        if uncertainty:
            reanalysis_notes += f"\nUncertainty: {uncertainty}"
            
        update_data['help_text'] = reanalysis_notes
        
        supabase_service.client.table('salesforce_fields').update(update_data).eq('id', field['id']).execute()
        
        logger.info(f"✅ Smart re-analysis complete - Confidence: {old_confidence} → {new_confidence}")
        
    except Exception as e:
        logger.error(f"❌ Smart re-analysis failed: {e}")
    finally:
        supabase_service.close()

async def analyze_fields_contextual_background(fields: List[dict], context_info: str, api_key: str, supabase_service: SupabaseService, job_id: str = None):
    """Background task for contextual field analysis with optional user-provided context."""
    has_context = context_info and context_info.strip() and context_info.strip() != 'No additional context provided'
    analysis_type = "contextual analysis" if has_context else "initial analysis"
    logger.info(f"🧠 Starting {analysis_type} of {len(fields)} fields... (Job ID: {job_id})")
    
    # Create admin client for job updates
    from supabase import create_client
    admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY) if job_id else None
    
    try:
        # Update job status to in_progress
        if job_id and admin_client:
            admin_client.table('analysis_jobs').update({
                'status': 'in_progress',
                'started_at': 'now()'
            }).eq('id', job_id).execute()
            logger.info(f"📝 Updated job {job_id} status to in_progress")
        
        enhanced_service = EnhancedAnalysisService(api_key=api_key)
        analyzed_count = 0
        failed_count = 0
        batch_updates = []
        batch_size = 25

        for field in fields:
            try:
                logger.info(f"🔍 Contextual analyzing {field['object_name']}.{field['field_name']}")
                
                # Create enhanced field metadata with context
                field_metadata = {
                    'name': field['field_name'],
                    'label': field.get('field_label', ''),
                    'type': field.get('field_type', ''),
                    'custom': field.get('is_custom', False),
                    'inlineHelpText': field.get('description', ''),
                    'contextual_info': context_info  # Add the user-provided context
                }
                
                # Use the enhanced service with the contextual information
                analysis_result = enhanced_service.analyze_field_with_context(field_metadata, field['object_name'], context_info)
                
                # Prepare update data
                update_data = {
                    'ai_description': analysis_result.get('description'),
                    'confidence_score': analysis_result.get('confidence_score'),
                    'analysis_status': 'needs_review' if analysis_result.get('needs_review') else 'completed',
                    'source': 'ai_generated'  # Use valid enum value for contextual analysis
                }
                
                # Add context metadata to help_text (only if context is provided)
                help_notes = []
                if context_info and context_info.strip() and context_info.strip() != 'No additional context provided':
                    context_note = f"Analyzed with context: {context_info[:200]}"
                    help_notes.append(context_note)
                else:
                    help_notes.append("Analyzed without additional context")
                
                assumptions = analysis_result.get('assumptions_made', [])
                uncertainty = analysis_result.get('uncertainty_notes', '')
                
                if assumptions:
                    help_notes.append(f"Assumptions: {', '.join(assumptions)}")
                if uncertainty:
                    help_notes.append(f"Uncertainty: {uncertainty}")
                
                update_data['help_text'] = '; '.join(help_notes)
                
                # Add to batch
                batch_updates.append({
                    'field_id': field['id'],
                    'data': update_data
                })
                
                analyzed_count += 1
                logger.info(f"✅ Contextual analysis complete for {field['object_name']}.{field['field_name']} - Confidence: {analysis_result.get('confidence_score')}")
                
                # Update job progress periodically
                if job_id and admin_client and (analyzed_count + failed_count) % 5 == 0:
                    try:
                        admin_client.table('analysis_jobs').update({
                            'processed_items': analyzed_count + failed_count,
                            'failed_items': failed_count
                        }).eq('id', job_id).execute()
                    except Exception as job_error:
                        logger.error(f"Failed to update job progress: {job_error}")
                
                # Process in batches
                if len(batch_updates) >= batch_size:
                    logger.info(f"📦 Processing contextual batch of {len(batch_updates)} updates...")
                    supabase_service.batch_update_field_descriptions(DEFAULT_ORG_ID, batch_updates)
                    batch_updates = []
                    
            except Exception as e:
                logger.error(f"Error analyzing field {field.get('field_name', 'unknown')}: {e}")
                failed_count += 1
                
                # Update job progress for failed items
                if job_id and admin_client:
                    try:
                        admin_client.table('analysis_jobs').update({
                            'processed_items': analyzed_count + failed_count,
                            'failed_items': failed_count
                        }).eq('id', job_id).execute()
                    except Exception as job_error:
                        logger.error(f"Failed to update job progress: {job_error}")
                continue
        
        # Process final batch
        if batch_updates:
            logger.info(f"📦 Processing final contextual batch of {len(batch_updates)} updates...")
            supabase_service.batch_update_field_descriptions(DEFAULT_ORG_ID, batch_updates)
        
        logger.info(f"🎉 Contextual analysis completed: {analyzed_count} fields analyzed")
        
        # Update job to completed
        if job_id and admin_client:
            try:
                final_status = 'completed' if failed_count == 0 else 'completed_with_errors'
                admin_client.table('analysis_jobs').update({
                    'status': final_status,
                    'processed_items': analyzed_count + failed_count,
                    'failed_items': failed_count,
                    'completed_at': 'now()',
                    'results': {
                        'analyzed_count': analyzed_count,
                        'failed_count': failed_count,
                        'total_fields': len(fields),
                        'analysis_type': analysis_type
                    }
                }).eq('id', job_id).execute()
                logger.info(f"📝 Updated job {job_id} status to {final_status}")
            except Exception as job_error:
                logger.error(f"Failed to update job completion: {job_error}")
        
    except Exception as e:
        logger.error(f"💥 Contextual background analysis failed: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        
        # Update job to failed
        if job_id and admin_client:
            try:
                admin_client.table('analysis_jobs').update({
                    'status': 'failed',
                    'error_message': str(e),
                    'completed_at': 'now()'
                }).eq('id', job_id).execute()
                logger.info(f"📝 Updated job {job_id} status to failed")
            except Exception as job_error:
                logger.error(f"Failed to update job error status: {job_error}")
    finally:
        supabase_service.close()

async def analyze_fields_batch_background(fields: List[dict], api_key: str, supabase_service: SupabaseService):
    """Background task for batch field analysis - processes multiple fields per AI request."""
    logger.info(f"🚀 Starting BATCH analysis of {len(fields)} fields (cost-optimized)...")
    
    try:
        enhanced_service = EnhancedAnalysisService(api_key=api_key)
        successful_updates = 0
        failed_updates = 0
        failed_fields = []
        total_requests = 0
        batch_size = 10

        for i in range(0, len(fields), batch_size):
            batch = fields[i:i + batch_size]
            total_requests += 1
            
            try:
                logger.info(f"📦 Processing batch {total_requests}: {len(batch)} fields")
                
                batch_prompt = create_batch_analysis_prompt(batch)
                batch_result = enhanced_service.analyze_fields_batch(batch_prompt, batch)
                
                batch_updates = []
                for j, field in enumerate(batch):
                    if j < len(batch_result.get('field_analyses', [])):
                        analysis = batch_result['field_analyses'][j]
                        description = analysis.get('description', '')
                        
                        if "analysis failed" in description.lower():
                            failed_updates += 1
                            failed_fields.append(field['field_name'])
                            logger.warning(f"❌ Analysis failed for {field['object_name']}.{field['field_name']}: {description}")
                        else:
                            update_data = {
                                'ai_description': description,
                                'confidence_score': analysis.get('confidence_score', 6.0),
                                'analysis_status': 'needs_review' if analysis.get('needs_review') else 'completed',
                                'source': 'ai_generated',
                                'help_text': f"Batch analyzed: {analysis.get('reasoning', '')}"
                            }
                            batch_updates.append({'field_id': field['id'], 'data': update_data})
                            successful_updates += 1
                            logger.info(f"✅ Batch analyzed {field['object_name']}.{field['field_name']} - Confidence: {analysis.get('confidence_score', 6.0)}")

                if batch_updates:
                    logger.info(f"💾 Saving batch of {len(batch_updates)} field updates...")
                    supabase_service.batch_update_field_descriptions("230fdcf4-2a33-4fb1-a30f-a5c80570f994", batch_updates)
                    
            except Exception as batch_error:
                logger.error(f"Error processing batch {total_requests}: {batch_error}")
                failed_updates += len(batch)
                failed_fields.extend([f.get('field_name', 'unknown') for f in batch])
        
        logger.info(f"🎉 BATCH analysis completed. Successful: {successful_updates}, Failed: {failed_updates}. Total AI requests: {total_requests}.")
        if failed_updates > 0:
            logger.warning(f"Failed fields: {', '.join(failed_fields)}")
            
    except Exception as e:
        logger.error(f"💥 Batch background analysis failed: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")


def create_batch_analysis_prompt(fields: List[dict]) -> str:
    """Create optimized prompt for batch field analysis."""
    object_name = fields[0].get('object_name', 'Unknown')
    
    prompt = f"""
Analyze these {len(fields)} Salesforce fields from the {object_name} object. For each field, provide:
1. Business purpose and usage
2. Confidence score (1-10)
3. Whether it needs manual review

Fields to analyze:
"""
    
    for i, field in enumerate(fields, 1):
        prompt += f"""
{i}. Field: {field.get('field_name', 'Unknown')}
   Label: {field.get('field_label', 'No label')}
   Type: {field.get('data_type', 'Unknown')} ({'Custom' if field.get('is_custom') else 'Standard'})
   Help Text: {field.get('description', 'None') or 'None'}
"""
    
    prompt += """
Respond in JSON format:
{
  "field_analyses": [
    {
      "field_name": "field_name_here",
      "description": "business purpose description",
      "confidence_score": 8.5,
      "needs_review": false,
      "reasoning": "why this confidence score"
    }
  ]
}

Focus on business context and practical usage. Consider field relationships within the same object.
"""
    
    return prompt

@app.post("/api/ai/query")
async def process_ai_query(
    request: AIQueryRequest,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Process natural language queries about metadata."""
    try:
        # Build context from current state and conversation
        metadata_context = await build_metadata_context(
            request.context, 
            request.includeDataSamples, 
            supabase
        )
        
        # Initialize enhanced AI service and process the query
        analysis_service = EnhancedAnalysisService(api_key=os.getenv("GOOGLE_API_KEY"))
        ai_response = await analysis_service.process_natural_language_query(
            query=request.query,
            metadata_context=metadata_context,
            conversation_history=request.context.get('conversationHistory', []),
            session_id=request.sessionId
        )
        
        return {
            "content": ai_response.get("response", "I couldn't process that query. Please try rephrasing."),
            "suggestions": ai_response.get("suggestions", []),
            "actions": ai_response.get("actions", []),
            "dataPreview": ai_response.get("dataPreview") if request.includeDataSamples else None,
            "confidence": ai_response.get("confidence", 0.8)
        }
        
    except Exception as e:
        logger.error(f"Error processing AI query: {e}")
        return {
            "content": "I encountered an error while processing your query. Please try again or rephrase your question.",
            "suggestions": [
                "Try asking about a specific object like 'What fields does Account have?'",
                "Ask about relationships like 'What objects are connected to Opportunity?'",
                "Request field details like 'Tell me about required fields in Contact'"
            ],
            "actions": [],
            "dataPreview": None,
            "confidence": 0.0
        }
    finally:
        supabase.close()

@app.post("/api/search/global")
async def global_search(
    request: GlobalSearchRequest,
    supabase: SupabaseService = Depends(get_supabase_service)
):
    """Perform global search across fields and objects."""
    try:
        search_results = {
            "search_term": request.search_term,
            "search_type": request.search_type,
            "results": [],
            "total_found": 0
        }
        
        if request.search_type in ["fields", "all"]:
            # Search fields by name and description
            field_results = await search_fields_global(
                supabase, 
                request.search_term, 
                request.limit
            )
            search_results["results"].extend(field_results)
            
        if request.search_type in ["objects", "all"]:
            # Search objects by name
            object_results = await search_objects_global(
                supabase, 
                request.search_term, 
                request.limit
            )
            search_results["results"].extend(object_results)
            
        search_results["total_found"] = len(search_results["results"])
        
        return search_results
        
    except Exception as e:
        logger.error(f"Error in global search: {e}")
        raise HTTPException(status_code=500, detail="Global search failed")

async def search_fields_global(supabase: SupabaseService, search_term: str, limit: int) -> List[Dict]:
    """Search for fields containing the search term."""
    try:
        # Get all fields and filter by search term
        all_objects = supabase.get_objects_summary(DEFAULT_ORG_ID)
        results = []
        
        for obj in all_objects:
            object_name = obj["object_name"]
            fields = supabase.get_fields_by_object(DEFAULT_ORG_ID, object_name)
            
            for field in fields:
                field_name = field.get("field_name", "").lower()
                field_label = field.get("field_label", "").lower()
                description = field.get("ai_description", field.get("description", "")).lower()
                
                if (search_term.lower() in field_name or 
                    search_term.lower() in field_label or 
                    search_term.lower() in description):
                    
                    results.append({
                        "type": "field",
                        "object_name": object_name,
                        "field_name": field.get("field_name"),
                        "field_label": field.get("field_label"),
                        "field_type": field.get("field_type"),
                        "description": field.get("ai_description", field.get("description", "")),
                        "match_reason": get_match_reason(field, search_term),
                        "url": f"/platform/salesforce/objects/{object_name}"
                    })
                    
                    if len(results) >= limit:
                        return results
                        
        return results
        
    except Exception as e:
        logger.error(f"Error searching fields: {e}")
        return []

async def search_objects_global(supabase: SupabaseService, search_term: str, limit: int) -> List[Dict]:
    """Search for objects containing the search term."""
    try:
        all_objects = supabase.get_objects_summary(DEFAULT_ORG_ID)
        results = []
        
        for obj in all_objects:
            object_name = obj["object_name"].lower()
            
            if search_term.lower() in object_name:
                results.append({
                    "type": "object",
                    "object_name": obj["object_name"],
                    "total_fields": obj.get("total_fields", 0),
                    "custom_fields": obj.get("custom_fields", 0),
                    "match_reason": "Object name contains search term",
                    "url": f"/platform/salesforce/objects/{obj['object_name']}"
                })
                
                if len(results) >= limit:
                    break
                    
        return results
        
    except Exception as e:
        logger.error(f"Error searching objects: {e}")
        return []

def get_match_reason(field: Dict, search_term: str) -> str:
    """Determine why a field matched the search term."""
    search_lower = search_term.lower()
    field_name = field.get("field_name", "").lower()
    field_label = field.get("field_label", "").lower()
    description = field.get("ai_description", field.get("description", "")).lower()
    
    if search_lower in field_name:
        return "Field name contains search term"
    elif search_lower in field_label:
        return "Field label contains search term"
    elif search_lower in description:
        return "Description contains search term"
    else:
        return "Matches search criteria"

async def build_metadata_context(context: dict, include_samples: bool, supabase: SupabaseService) -> dict:
    """Build comprehensive metadata context for AI processing."""
    metadata_context = {
        "current_page": context.get("currentPage"),
        "objects": [],
        "relationships": [],
        "sample_data": [] if include_samples else None
    }
    
    try:
        # Get all objects summary
        objects_summary = supabase.get_objects_summary(DEFAULT_ORG_ID)
        metadata_context["objects"] = objects_summary
        
        # Build relationship intelligence
        try:
            rel_service = RelationshipIntelligenceService()
            
            # Get detailed field metadata for relationship analysis
            objects_with_fields = []
            for obj_summary in objects_summary[:10]:  # Limit to avoid performance issues
                obj_name = obj_summary["object_name"]
                fields = supabase.get_fields_by_object(DEFAULT_ORG_ID, obj_name)
                objects_with_fields.append({
                    "object_name": obj_name,
                    "fields": fields
                })
            
            # Analyze relationships
            relationship_map = rel_service.analyze_object_relationships(objects_with_fields)
            metadata_context["relationship_map"] = {
                "total_relationships": len(relationship_map.relationships),
                "object_hierarchy": relationship_map.object_hierarchy,
                "dependency_chains": relationship_map.dependency_chains
            }
            
            # Add relationship context for current object if specified
            if context.get("currentObject"):
                current_obj_connections = rel_service.get_object_connections(
                    context["currentObject"], 
                    relationship_map
                )
                metadata_context["current_object_relationships"] = current_obj_connections
            
        except Exception as e:
            logger.error(f"Error building relationship intelligence: {e}")
            metadata_context["relationship_map"] = {"error": "Relationship analysis unavailable"}
        
        # If user is viewing a specific object, get detailed info
        if context.get("currentObject"):
            object_name = context["currentObject"]
            fields = supabase.get_fields_by_object(DEFAULT_ORG_ID, object_name)
            metadata_context["current_object_fields"] = fields
            
            # Get live sample data if requested
            if include_samples and len(fields) > 0:
                try:
                    # Get live data from Salesforce
                    data_service = SalesforceDataService(org_alias='sandbox')
                    
                    # Get object statistics
                    stats = data_service.get_object_statistics(object_name)
                    metadata_context["object_statistics"] = stats
                    
                    # Get sample records if object has data
                    if stats.get("has_data", False):
                        field_names = [f["field_name"] for f in fields[:5]]  # First 5 fields
                        sample_data = data_service.get_object_data_sample(
                            object_name, 
                            field_names, 
                            limit=3
                        )
                        metadata_context["sample_data"] = sample_data
                        
                        # Get field value examples for interesting fields
                        metadata_context["field_examples"] = {}
                        for field in fields[:3]:  # First 3 fields for examples
                            field_name = field["field_name"]
                            if field.get("field_type") in ["picklist", "text", "string"]:
                                examples = data_service.get_field_value_examples(
                                    object_name, 
                                    field_name, 
                                    limit=5
                                )
                                if examples.get("unique_values", 0) > 0:
                                    metadata_context["field_examples"][field_name] = examples
                    
                except Exception as e:
                    logger.error(f"Error fetching live data samples: {e}")
                    # Fallback to metadata-only samples
                    sample_fields = fields[:5]
                    metadata_context["sample_data"] = {
                        "object_name": object_name,
                        "sample_count": 0,
                        "fields": [f["field_name"] for f in sample_fields],
                        "records": [],
                        "error": "Live data unavailable, showing metadata only"
                    }
        
        return metadata_context
        
    except Exception as e:
        logger.error(f"Error building metadata context: {e}")
        return metadata_context

async def process_simple_query(query: str, metadata_context: dict, session_id: str) -> dict:
    """Process queries with simple pattern matching until full AI is implemented."""
    query_lower = query.lower()
    
    # Simple pattern matching for MVP
    if "account" in query_lower and ("field" in query_lower or "what" in query_lower):
        account_obj = next((obj for obj in metadata_context["objects"] if obj["object_name"] == "Account"), None)
        if account_obj:
            return {
                "response": f"The Account object has {account_obj['total_fields']} total fields, including {account_obj['custom_fields']} custom fields. Account is one of the core Salesforce objects representing customer companies or organizations.\n\nKey characteristics:\n• It's connected to Contacts (people at the company)\n• It's related to Opportunities (potential deals)\n• It tracks company information like Industry, Annual Revenue, and Type",
                "suggestions": [
                    "Show me required fields in Account",
                    "What objects are related to Account?", 
                    "How is Account connected to Opportunity?"
                ],
                "actions": [
                    {
                        "label": "View Account Fields",
                        "action": "navigate",
                        "data": {"url": "/platform/salesforce/objects/Account"}
                    }
                ],
                "confidence": 0.9
            }
    
    elif "object" in query_lower and ("how many" in query_lower or "list" in query_lower):
        total_objects = len(metadata_context["objects"])
        object_names = [obj["object_name"] for obj in metadata_context["objects"]]
        return {
            "response": f"You have {total_objects} objects in your Salesforce org:\n\n" + "\n".join([f"• {name}" for name in object_names[:10]]) + (f"\n... and {total_objects - 10} more" if total_objects > 10 else ""),
            "suggestions": [
                "Tell me about the Account object",
                "What's the relationship between Contact and Account?",
                "Show me objects with the most fields"
            ],
            "actions": [
                {
                    "label": "View All Objects",
                    "action": "navigate", 
                    "data": {"url": "/platform/salesforce/objects"}
                }
            ],
            "confidence": 0.95
        }
    
    elif "relationship" in query_lower or "connect" in query_lower or "related" in query_lower:
        return {
            "response": "Salesforce objects are connected through lookup and master-detail relationships. Here are the key connections:\n\n• Account → Contact (1-to-many): Companies have multiple contacts\n• Account → Opportunity (1-to-many): Companies can have multiple deals\n• Contact → Opportunity (many-to-many): People can be involved in multiple deals\n• Opportunity → Product2 (through OpportunityLineItem): Deals contain products\n\nThese relationships help maintain data integrity and enable reporting across objects.",
            "suggestions": [
                "Show me all fields that reference Account",
                "What objects are connected to Opportunity?",
                "How does lead conversion work?"
            ],
            "actions": [],
            "confidence": 0.85
        }
    
    else:
        # Default helpful response
        total_objects = len(metadata_context["objects"])
        return {
            "response": f"I can help you explore your Salesforce metadata! You have {total_objects} objects with thousands of fields. I can answer questions about:\n\n• Object details and field counts\n• Relationships between objects\n• Field types and requirements\n• Business processes and data flow\n\nTry asking something specific about your metadata!",
            "suggestions": [
                "What objects do I have?",
                "Tell me about the Account object", 
                "Show me required fields in Contact",
                "How are objects related to each other?"
            ],
            "actions": [
                {
                    "label": "Browse All Objects",
                    "action": "navigate",
                    "data": {"url": "/platform/salesforce/objects"}
                }
            ],
            "confidence": 0.7
        }

@app.post("/api/metadata/extract-comprehensive")
async def extract_comprehensive_metadata(
    request: MetadataExtractionRequest,
    background_tasks: BackgroundTasks
):
    """Extract comprehensive metadata including flows, validation rules, etc."""
    try:
        metadata_service = ComprehensiveMetadataService(org_alias='sandbox')
        
        # Run extraction in background
        background_tasks.add_task(
            run_comprehensive_metadata_extraction,
            request.priority_level,
            request.categories
        )
        
        return {
            "message": f"Comprehensive metadata extraction started (priority {request.priority_level})",
            "status": "queued",
            "priority_level": request.priority_level,
            "categories": request.categories or "all"
        }
        
    except Exception as e:
        logger.error(f"Error starting comprehensive metadata extraction: {e}")
        raise HTTPException(status_code=500, detail="Failed to start metadata extraction")

@app.get("/api/metadata/types-overview")
async def get_metadata_types_overview():
    """Get overview of all available metadata types and categories."""
    try:
        metadata_service = ComprehensiveMetadataService(org_alias='sandbox')
        overview = metadata_service.get_metadata_overview()
        return overview
        
    except Exception as e:
        logger.error(f"Error getting metadata types overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to get metadata overview")

@app.post("/api/data/analyze-comprehensive")
async def analyze_object_data_comprehensive(request: DataAnalysisRequest):
    """Get comprehensive data analysis for a Salesforce object."""
    try:
        data_service = SalesforceDataService(org_alias='sandbox')
        
        if request.include_field_analysis or request.include_data_quality or request.include_usage_patterns:
            # Full comprehensive analysis
            analysis = data_service.get_comprehensive_data_analysis(request.object_name)
        else:
            # Basic statistics only
            analysis = {
                "object_name": request.object_name,
                "record_statistics": data_service.get_object_statistics(request.object_name),
                "analysis_timestamp": datetime.now().isoformat()
            }
        
        return analysis
        
    except Exception as e:
        logger.error(f"Error analyzing object data for {request.object_name}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to analyze {request.object_name} data")

@app.get("/api/data/quick-insights/{object_name}")
async def get_quick_data_insights(object_name: str):
    """Get quick data insights for an object (faster than comprehensive analysis)."""
    try:
        data_service = SalesforceDataService(org_alias='sandbox')
        
        # Get basic stats and a few key insights
        basic_stats = data_service.get_object_statistics(object_name)
        sample_data = data_service.get_object_data_sample(object_name, limit=3)
        
        insights = {
            "object_name": object_name,
            "basic_statistics": basic_stats,
            "sample_data": sample_data,
            "generated_at": datetime.now().isoformat(),
            "analysis_type": "quick_insights"
        }
        
        # Add field examples for interesting fields if we have data
        if basic_stats.get("has_data", False):
            try:
                field_examples = {}
                # Get examples for first few string/picklist fields
                describe_result = data_service._get_object_describe(object_name)
                if describe_result:
                    string_fields = [
                        field['name'] for field in describe_result.get('fields', [])[:10]
                        if field.get('type') in ['string', 'picklist', 'textarea'] 
                        and field.get('name') not in ['Id', 'CreatedDate', 'LastModifiedDate']
                    ][:3]  # Limit to 3 fields
                    
                    for field_name in string_fields:
                        examples = data_service.get_field_value_examples(object_name, field_name, limit=5)
                        if examples.get("values"):
                            field_examples[field_name] = examples
                
                insights["field_examples"] = field_examples
                
            except Exception as e:
                logger.warning(f"Could not get field examples for {object_name}: {e}")
        
        return insights
        
    except Exception as e:
        logger.error(f"Error getting quick insights for {object_name}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get insights for {object_name}")

async def run_comprehensive_metadata_extraction(priority_level: int, categories: List[str] = None):
    """Background task to run comprehensive metadata extraction."""
    try:
        logger.info(f"🚀 Starting comprehensive metadata extraction (priority {priority_level})")
        
        metadata_service = ComprehensiveMetadataService(org_alias='sandbox')
        results = await metadata_service.extract_all_metadata(priority_filter=priority_level)
        
        # TODO: Store results in database for future retrieval
        # For now, just log the summary
        summary = results.get("extraction_summary", {})
        logger.info(f"✅ Metadata extraction completed: {summary.get('successful_extractions', 0)}/{summary.get('total_types', 0)} successful")
        
        # Could save to a metadata_extractions table in Supabase here
        
    except Exception as e:
        logger.error(f"❌ Comprehensive metadata extraction failed: {e}")

@app.get("/api/metadata/types-overview")
async def get_metadata_types_overview():
    """Get overview of all available metadata types for extraction."""
    try:
        metadata_service = ComprehensiveMetadataService(org_alias="sandbox")
        overview = metadata_service.get_metadata_overview()
        
        return {
            "success": True,
            "overview": overview,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting metadata types overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/metadata/extract-priority-enhanced")
async def extract_priority_metadata_enhanced(
    priority: int = Query(default=1, ge=1, le=5, description="Priority level (1=highest impact, 5=lowest)"),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Extract metadata by priority level with enhanced categorization."""
    try:
        # Start background task for metadata extraction
        background_tasks.add_task(extract_priority_metadata_enhanced_task, priority)
        
        metadata_service = ComprehensiveMetadataService(org_alias="sandbox")
        overview = metadata_service.get_metadata_overview()
        
        # Count how many types will be extracted at this priority
        types_to_extract = [
            item for priority_list in overview["by_priority"].values() 
            for item in priority_list 
            if list(overview["by_priority"].keys())[list(overview["by_priority"].values()).index(priority_list)] <= priority
        ]
        
        return {
            "success": True,
            "message": f"Started enhanced metadata extraction for priority {priority} types",
            "priority_level": priority,
            "types_to_extract": len(types_to_extract),
            "categories": list(overview["by_category"].keys()),
            "status": "extraction_started",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error starting enhanced priority metadata extraction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def extract_priority_metadata_enhanced_task(priority: int):
    """Enhanced background task to extract metadata by priority with detailed categorization."""
    try:
        logger.info(f"🚀 Starting enhanced priority {priority} metadata extraction...")
        
        metadata_service = ComprehensiveMetadataService(org_alias="sandbox")
        results = await metadata_service.extract_priority_metadata(priority=priority)
        
        # Log detailed results by category
        summary = results.get('extraction_summary', {})
        logger.info(f"✅ Enhanced metadata extraction completed")
        logger.info(f"📊 Total: {summary.get('successful_extractions', 0)}/{summary.get('total_types', 0)} successful")
        
        # Log category-wise results
        for category, category_results in results.get('metadata_by_category', {}).items():
            successful_in_category = sum(1 for result in category_results if result.get('status') == 'success')
            total_in_category = len(category_results)
            logger.info(f"📋 {category}: {successful_in_category}/{total_in_category} successful")
            
            # Log high-impact findings
            for result in category_results:
                if result.get('status') == 'success' and result.get('count', 0) > 0:
                    logger.info(f"  ✅ {result.get('display_name', 'Unknown')}: {result.get('count', 0)} items found")
        
        # TODO: Store results in database with proper categorization
        # This would require extending the database schema to handle different metadata types
        
    except Exception as e:
        logger.error(f"❌ Error in enhanced priority metadata extraction task: {e}") 