#!/usr/bin/env python3
"""
Comprehensive Salesforce Metadata Extraction Script

This script extracts various types of Salesforce metadata and stores them 
in the Supabase database for frontend consumption.
"""

import asyncio
import json
import subprocess
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from app.db.supabase_service import SupabaseService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MetadataExtractor:
    """Extract and store various types of Salesforce metadata."""
    
    def __init__(self, org_alias: str = "sandbox"):
        self.org_alias = org_alias
        
        # Initialize Supabase with environment variables
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_ANON_KEY')
        service_role_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
        
        if not supabase_url or not supabase_key:
            raise ValueError("Missing Supabase configuration. Please set SUPABASE_URL and SUPABASE_ANON_KEY environment variables.")
        
        self.supabase = SupabaseService(
            supabase_url=supabase_url,
            supabase_key=supabase_key,
            service_role_key=service_role_key
        )
        
        # Define metadata types to extract
        self.metadata_types = {
            'ValidationRule': {
                'name': 'Validation Rules',
                'table': 'validation_rules',
                'category': 'automation'
            },
            'ApexClass': {
                'name': 'Apex Classes', 
                'table': 'apex_classes',
                'category': 'automation'
            },
            'ApexTrigger': {
                'name': 'Apex Triggers',
                'table': 'apex_triggers', 
                'category': 'automation'
            },
            'Profile': {
                'name': 'Profiles',
                'table': 'profiles',
                'category': 'security'
            },
            'PermissionSet': {
                'name': 'Permission Sets',
                'table': 'permission_sets',
                'category': 'security'
            },
            'Layout': {
                'name': 'Page Layouts',
                'table': 'layouts',
                'category': 'user_experience'
            },
            'ListView': {
                'name': 'List Views',
                'table': 'list_views',
                'category': 'user_experience'
            },
            'CustomApplication': {
                'name': 'Custom Applications',
                'table': 'custom_applications',
                'category': 'user_experience'
            },
            'WorkflowRule': {
                'name': 'Workflow Rules',
                'table': 'workflow_rules',
                'category': 'automation'
            },
            'ConnectedApp': {
                'name': 'Connected Apps',
                'table': 'connected_apps',
                'category': 'integration'
            }
        }
    
    def extract_metadata_type(self, metadata_type: str) -> List[Dict]:
        """Extract a specific metadata type using Salesforce CLI."""
        try:
            logger.info(f"🔍 Extracting {metadata_type} metadata...")
            
            cmd = [
                "sf", "org", "list", "metadata",
                "--metadata-type", metadata_type,
                "--target-org", self.org_alias,
                "--json"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            
            if data.get("status") == 0:
                items = data.get("result", [])
                logger.info(f"✅ Found {len(items)} {metadata_type} items")
                return items
            else:
                logger.warning(f"⚠️ No {metadata_type} found or command failed")
                return []
                
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to extract {metadata_type}: {e}")
            return []
        except json.JSONDecodeError as e:
            logger.error(f"❌ Failed to parse JSON for {metadata_type}: {e}")
            return []
    
    def transform_metadata_item(self, item: Dict, metadata_type: str) -> Dict:
        """Transform raw metadata item into standardized format."""
        return {
            'platform': 'salesforce',
            'metadata_type': metadata_type,
            'full_name': item.get('fullName', ''),
            'name': item.get('fullName', '').split('.')[-1],  # Get name after last dot
            'object_name': item.get('fullName', '').split('.')[0] if '.' in item.get('fullName', '') else None,
            'salesforce_id': item.get('id', ''),
            'file_name': item.get('fileName', ''),
            'created_date': item.get('createdDate'),
            'created_by_id': item.get('createdById', ''),
            'created_by_name': item.get('createdByName', ''),
            'last_modified_date': item.get('lastModifiedDate'),
            'last_modified_by_id': item.get('lastModifiedById', ''),
            'last_modified_by_name': item.get('lastModifiedByName', ''),
            'manageable_state': item.get('manageableState', ''),
            'namespace_prefix': item.get('namespacePrefix'),
            'category': self.metadata_types[metadata_type]['category'],
            'raw_metadata': json.dumps(item),
            'extracted_at': datetime.now().isoformat()
        }
    
    async def store_metadata_items(self, items: List[Dict], metadata_type: str) -> bool:
        """Store metadata items in Supabase using direct table operations."""
        if not items:
            logger.info(f"📭 No {metadata_type} items to store")
            return True
            
        try:
            # Transform items
            transformed_items = [
                self.transform_metadata_item(item, metadata_type) 
                for item in items
            ]
            
            # Clear existing data for this metadata type
            logger.info(f"🗑️ Clearing existing {metadata_type} data...")
            delete_result = self.supabase.client.table('salesforce_metadata')\
                .delete()\
                .eq('platform', 'salesforce')\
                .eq('metadata_type', metadata_type)\
                .execute()
            
            # Store new data in batches  
            batch_size = 100
            for i in range(0, len(transformed_items), batch_size):
                batch = transformed_items[i:i + batch_size]
                
                logger.info(f"📦 Storing batch {i//batch_size + 1} of {metadata_type} ({len(batch)} items)...")
                
                # Insert into salesforce_metadata table
                result = self.supabase.client.table('salesforce_metadata')\
                    .insert(batch)\
                    .execute()
                
                if not result.data:
                    logger.error(f"❌ Failed to store batch for {metadata_type}")
                    return False
            
            logger.info(f"✅ Successfully stored {len(transformed_items)} {metadata_type} items")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error storing {metadata_type}: {e}")
            return False
    
    async def extract_and_store_all(self) -> Dict[str, Any]:
        """Extract and store all configured metadata types."""
        logger.info("🚀 Starting comprehensive metadata extraction...")
        
        results = {
            'success': {},
            'failed': {},
            'summary': {
                'total_types': len(self.metadata_types),
                'successful': 0,
                'failed': 0,
                'total_items': 0
            }
        }
        
        for metadata_type, config in self.metadata_types.items():
            try:
                logger.info(f"\n📊 Processing {config['name']} ({metadata_type})...")
                
                # Extract metadata from Salesforce
                items = self.extract_metadata_type(metadata_type)
                
                if items:
                    # Store in database
                    success = await self.store_metadata_items(items, metadata_type)
                    
                    if success:
                        results['success'][metadata_type] = {
                            'name': config['name'],
                            'count': len(items),
                            'category': config['category']
                        }
                        results['summary']['successful'] += 1
                        results['summary']['total_items'] += len(items)
                        
                        logger.info(f"✅ {config['name']}: {len(items)} items processed successfully")
                    else:
                        results['failed'][metadata_type] = {
                            'name': config['name'],
                            'error': 'Failed to store in database'
                        }
                        results['summary']['failed'] += 1
                        logger.error(f"❌ {config['name']}: Failed to store")
                else:
                    results['success'][metadata_type] = {
                        'name': config['name'],
                        'count': 0,
                        'category': config['category']
                    }
                    results['summary']['successful'] += 1
                    logger.info(f"✅ {config['name']}: No items found (OK)")
                    
            except Exception as e:
                results['failed'][metadata_type] = {
                    'name': config.get('name', metadata_type),
                    'error': str(e)
                }
                results['summary']['failed'] += 1
                logger.error(f"❌ {config.get('name', metadata_type)}: {e}")
        
        # Print summary
        logger.info(f"\n📋 EXTRACTION SUMMARY:")
        logger.info(f"   Total Types: {results['summary']['total_types']}")
        logger.info(f"   Successful: {results['summary']['successful']}")
        logger.info(f"   Failed: {results['summary']['failed']}")
        logger.info(f"   Total Items: {results['summary']['total_items']}")
        
        if results['success']:
            logger.info(f"\n✅ SUCCESSFUL EXTRACTIONS:")
            for metadata_type, data in results['success'].items():
                logger.info(f"   • {data['name']}: {data['count']} items")
        
        if results['failed']:
            logger.info(f"\n❌ FAILED EXTRACTIONS:")
            for metadata_type, data in results['failed'].items():
                logger.info(f"   • {data['name']}: {data['error']}")
        
        return results

async def main():
    """Main execution function."""
    try:
        extractor = MetadataExtractor(org_alias="sandbox")
        results = await extractor.extract_and_store_all()
        
        # Return exit code based on results
        if results['summary']['failed'] == 0:
            logger.info("🎉 All metadata extraction completed successfully!")
            return 0
        else:
            logger.warning(f"⚠️ Extraction completed with {results['summary']['failed']} failures")
            return 1
            
    except Exception as e:
        logger.error(f"💥 Extraction failed: {e}")
        return 1
    finally:
        # Clean up
        if 'extractor' in locals():
            extractor.supabase.close()

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
