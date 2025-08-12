#!/usr/bin/env python3
"""
Parse Retrieved Salesforce Metadata XML Files
Extracts metadata from the downloaded XML files and stores in new schema
"""

import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path for imports
sys.path.append('src')

from app.db.supabase_service import SupabaseService

class MetadataXMLParser:
    """Parse Salesforce metadata XML files and store in database."""
    
    def __init__(self):
        self.org_id = "67b7a3b9-8cd7-49e1-b444-777c336ef90d"  # New DEFAULT_ORG_ID
        
        # Initialize Supabase
        self.supabase = SupabaseService(
            supabase_url=os.getenv('SUPABASE_URL'),
            supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY'),
            service_role_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY')
        )
        
        # Path to the retrieved metadata
        self.metadata_path = Path("sf-metadata-extraction/force-app/main/default")
        
        print(f"🔍 MetadataXMLParser initialized")
        print(f"   Target organization ID: {self.org_id}")
        print(f"   Metadata path: {self.metadata_path}")

    def parse_flow_xml(self, xml_file: Path) -> Optional[Dict]:
        """Parse a Flow XML file and extract metadata."""
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            
            # Flow metadata
            flow_data = {
                "full_name": xml_file.stem,  # Filename without .flow-meta.xml
                "display_name": None,
                "status": "Inactive",  # Default
                "flow_type": None,
                "trigger_type": None,
                "triggering_object": None,
                "description": None,
                "process_type": None,
                "is_active": False,
                "version_number": None,
                "raw_metadata": {}
            }
            
            # Parse XML elements (Salesforce uses namespace)
            namespace = {'': 'http://soap.sforce.com/2006/04/metadata'}
            
            # Extract key fields
            label_elem = root.find('.//label', namespace)
            if label_elem is not None:
                flow_data["display_name"] = label_elem.text
            
            status_elem = root.find('.//status', namespace)
            if status_elem is not None:
                flow_data["status"] = status_elem.text
                flow_data["is_active"] = status_elem.text == 'Active'
            
            process_type_elem = root.find('.//processType', namespace)
            if process_type_elem is not None:
                flow_data["process_type"] = process_type_elem.text
                flow_data["flow_type"] = process_type_elem.text
            
            description_elem = root.find('.//description', namespace)
            if description_elem is not None:
                flow_data["description"] = description_elem.text
            
            # Look for trigger information
            trigger_elem = root.find('.//triggerType', namespace)
            if trigger_elem is not None:
                flow_data["trigger_type"] = trigger_elem.text
            
            # Look for object triggers
            object_elem = root.find('.//object', namespace)
            if object_elem is not None:
                flow_data["triggering_object"] = object_elem.text
            
            # Store raw XML as dict for full metadata
            flow_data["raw_metadata"] = self.xml_to_dict(root)
            
            return flow_data
            
        except Exception as e:
            print(f"   ❌ Error parsing {xml_file}: {e}")
            return None

    def xml_to_dict(self, element) -> Dict:
        """Convert XML element to dictionary."""
        result = {}
        
        # Add attributes
        if element.attrib:
            result['@attributes'] = element.attrib
        
        # Add text content
        if element.text and element.text.strip():
            if len(element) == 0:
                return element.text.strip()
            else:
                result['#text'] = element.text.strip()
        
        # Add child elements
        for child in element:
            child_data = self.xml_to_dict(child)
            child_key = child.tag.split('}')[-1]  # Remove namespace
            
            if child_key in result:
                # Convert to list if multiple elements with same tag
                if not isinstance(result[child_key], list):
                    result[child_key] = [result[child_key]]
                result[child_key].append(child_data)
            else:
                result[child_key] = child_data
        
        return result

    def process_flows(self) -> int:
        """Process all Flow XML files."""
        print("\n📊 PROCESSING FLOW XML FILES")
        print("=" * 50)
        
        flows_dir = self.metadata_path / "flows"
        if not flows_dir.exists():
            print("   ⚠️ No flows directory found")
            return 0
        
        flow_files = list(flows_dir.glob("*.flow-meta.xml"))
        print(f"   Found {len(flow_files)} flow XML files")
        
        inserted_count = 0
        
        for flow_file in flow_files:
            flow_data = self.parse_flow_xml(flow_file)
            if not flow_data:
                continue
            
            try:
                # Prepare record for database
                flow_record = {
                    "organization_id": self.org_id,
                    "full_name": flow_data["full_name"],
                    "display_name": flow_data["display_name"],
                    "status": flow_data["status"],
                    "flow_type": flow_data["flow_type"],
                    "trigger_type": flow_data["trigger_type"],
                    "triggering_object": flow_data["triggering_object"],
                    "description": flow_data["description"],
                    "process_type": flow_data["process_type"],
                    "is_active": flow_data["is_active"],
                    "version_number": flow_data["version_number"],
                    "raw_metadata": flow_data["raw_metadata"],
                    "extracted_at": datetime.now().isoformat()
                }
                
                # Remove None values
                flow_record = {k: v for k, v in flow_record.items() if v is not None}
                
                # Insert into salesforce_flows table
                result = self.supabase.client.table("salesforce_flows").upsert(
                    flow_record,
                    on_conflict="organization_id,full_name"
                ).execute()
                
                if result.data:
                    inserted_count += 1
                    status_indicator = "🟢" if flow_data["is_active"] else "🔴"
                    print(f"   {status_indicator} {flow_data['full_name']} - {flow_data['status']}")
                
            except Exception as e:
                print(f"   ❌ Error inserting {flow_data['full_name']}: {e}")
        
        print(f"\n   📊 FLOWS SUMMARY: {inserted_count}/{len(flow_files)} flows processed")
        return inserted_count

    def process_other_metadata(self, metadata_type: str, file_pattern: str, table_name: str) -> int:
        """Process other metadata types (validation rules, apex classes, etc.)."""
        print(f"\n📊 PROCESSING {metadata_type.upper()} XML FILES")
        print("=" * 50)
        
        # Map metadata type to directory
        dir_mapping = {
            "ValidationRule": "validationRules",
            "ApexClass": "classes", 
            "ApexTrigger": "triggers",
            "Profile": "profiles",
            "Report": "reports",
            "Dashboard": "dashboards"
        }
        
        metadata_dir = self.metadata_path / dir_mapping.get(metadata_type, metadata_type.lower())
        if not metadata_dir.exists():
            print(f"   ⚠️ No {metadata_dir} directory found")
            return 0
        
        metadata_files = list(metadata_dir.glob(file_pattern))
        print(f"   Found {len(metadata_files)} {metadata_type} XML files")
        
        # For now, just count them - we can implement detailed parsing later
        return len(metadata_files)

    def run_processing(self):
        """Run the complete metadata processing."""
        print("🚀 STARTING XML METADATA PROCESSING")
        print("=" * 60)
        print(f"Target Organization: {self.org_id}")
        print(f"Metadata Path: {self.metadata_path}")
        print(f"Timestamp: {datetime.now().isoformat()}")
        
        total_processed = 0
        
        try:
            # Process flows (main focus)
            total_processed += self.process_flows()
            
            # Check for other metadata types
            other_metadata = [
                ("ValidationRule", "*.validationRule-meta.xml", "salesforce_validation_rules"),
                ("ApexClass", "*.cls-meta.xml", "salesforce_apex_classes"),
                ("ApexTrigger", "*.trigger-meta.xml", "salesforce_apex_triggers"),
                ("Profile", "*.profile-meta.xml", "salesforce_profiles"),
                ("Report", "*.report-meta.xml", "salesforce_reports"),
                ("Dashboard", "*.dashboard-meta.xml", "salesforce_dashboards")
            ]
            
            for metadata_type, pattern, table in other_metadata:
                count = self.process_other_metadata(metadata_type, pattern, table)
                print(f"   📁 {metadata_type}: {count} files found")
            
            print("\n" + "=" * 60)
            print("🎉 PROCESSING COMPLETE!")
            print(f"   Total flows processed: {total_processed}")
            print(f"   Processing time: {datetime.now().isoformat()}")
            
            # Show final summary
            self.show_processing_summary()
            
        except Exception as e:
            print(f"\n❌ PROCESSING FAILED: {e}")
            raise
        finally:
            self.supabase.close()

    def show_processing_summary(self):
        """Show summary of processed metadata."""
        print("\n📊 PROCESSING SUMMARY")
        print("=" * 50)
        
        try:
            result = self.supabase.client.table('salesforce_flows').select('*', count='exact').limit(0).execute()
            count = result.count if hasattr(result, 'count') else 0
            print(f"   salesforce_flows: {count:,} records")
            
            # Check a few sample flows
            if count > 0:
                sample_result = self.supabase.client.table('salesforce_flows').select('full_name,display_name,status,flow_type').limit(5).execute()
                print(f"   Sample flows:")
                for flow in sample_result.data or []:
                    status_icon = "🟢" if flow.get('status') == 'Active' else "🔴"
                    print(f"     {status_icon} {flow.get('full_name')} - {flow.get('flow_type', 'N/A')}")
                    
        except Exception as e:
            print(f"   Error getting summary: {e}")

if __name__ == "__main__":
    # Change to project root directory
    os.chdir('/Users/zhijun/Cursor Projects/salesforce-ai-colleague')
    
    parser = MetadataXMLParser()
    parser.run_processing()

