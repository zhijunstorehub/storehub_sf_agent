#!/usr/bin/env python3
"""
Extract Comprehensive Salesforce Metadata to New Schema
Populates the new salesforce_* tables with actual Salesforce data
"""

import os
import json
import subprocess
import sys
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path for imports
sys.path.append('src')

from app.db.supabase_service import SupabaseService

class NewSchemaMetadataExtractor:
    """Extract Salesforce metadata into new salesforce_* tables."""
    
    def __init__(self, org_alias: str = "zj"):
        self.org_alias = org_alias
        self.org_id = "67b7a3b9-8cd7-49e1-b444-777c336ef90d"  # New DEFAULT_ORG_ID
        
        # Initialize Supabase
        self.supabase = SupabaseService(
            supabase_url=os.getenv('SUPABASE_URL'),
            supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY'),
            service_role_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY')
        )
        
        print(f"🚀 NewSchemaMetadataExtractor initialized for org: {org_alias}")
        print(f"   Target organization ID: {self.org_id}")

    def run_sf_command(self, command: List[str]) -> Optional[Dict]:
        """Run Salesforce CLI command and return JSON result."""
        try:
            full_command = ["sf"] + command + ["--target-org", self.org_alias, "--json"]
            print(f"   Running: {' '.join(full_command)}")
            
            result = subprocess.run(full_command, capture_output=True, text=True, check=True)
            return json.loads(result.stdout)
            
        except subprocess.CalledProcessError as e:
            print(f"   ❌ Command failed: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"   ❌ JSON decode error: {e}")
            return None

    def extract_flows(self) -> int:
        """Extract flows into salesforce_flows table."""
        print("\n📊 EXTRACTING FLOWS")
        print("=" * 50)
        
        # Get flow definitions
        flows_data = self.run_sf_command([
            "data", "query", 
            "--query", """
            SELECT Id, DeveloperName, MasterLabel, ProcessType, TriggerType, 
                   TriggerObjectOrEvent.QualifiedApiName, Description, 
                   IsActive, VersionNumber, IsTemplate,
                   CreatedBy.Name, CreatedDate, LastModifiedBy.Name, LastModifiedDate,
                   ManageableState, NamespacePrefix
            FROM FlowDefinitionView 
            ORDER BY DeveloperName
            """
        ])
        
        if not flows_data or not flows_data.get('result', {}).get('records'):
            print("   ⚠️ No flows found")
            return 0
        
        flows = flows_data['result']['records']
        print(f"   Found {len(flows)} flows to process")
        
        inserted_count = 0
        
        for flow in flows:
            try:
                flow_record = {
                    "organization_id": self.org_id,
                    "full_name": flow.get("DeveloperName"),
                    "display_name": flow.get("MasterLabel"),
                    "salesforce_id": flow.get("Id"),
                    "status": "Active" if flow.get("IsActive") else "Inactive",
                    "flow_type": flow.get("ProcessType"),
                    "trigger_type": flow.get("TriggerType"),
                    "triggering_object": flow.get("TriggerObjectOrEvent", {}).get("QualifiedApiName") if flow.get("TriggerObjectOrEvent") else None,
                    "description": flow.get("Description"),
                    "version_number": flow.get("VersionNumber"),
                    "is_active": flow.get("IsActive", False),
                    "created_by_name": flow.get("CreatedBy", {}).get("Name") if flow.get("CreatedBy") else None,
                    "created_date": flow.get("CreatedDate"),
                    "last_modified_by_name": flow.get("LastModifiedBy", {}).get("Name") if flow.get("LastModifiedBy") else None,
                    "last_modified_date": flow.get("LastModifiedDate"),
                    "manageable_state": flow.get("ManageableState"),
                    "namespace_prefix": flow.get("NamespacePrefix"),
                    "raw_metadata": flow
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
                    print(f"   ✅ {flow.get('DeveloperName')} - {flow.get('ProcessType')}")
                
            except Exception as e:
                print(f"   ❌ Error processing flow {flow.get('DeveloperName')}: {e}")
        
        print(f"\n   📊 FLOWS SUMMARY: {inserted_count}/{len(flows)} flows inserted")
        return inserted_count

    def extract_validation_rules(self) -> int:
        """Extract validation rules into salesforce_validation_rules table."""
        print("\n📊 EXTRACTING VALIDATION RULES")
        print("=" * 50)
        
        # Get validation rules
        validation_data = self.run_sf_command([
            "data", "query",
            "--query", """
            SELECT Id, DeveloperName, MasterLabel, EntityDefinition.QualifiedApiName,
                   IsActive, ValidationFormula, ErrorMessage, ErrorDisplayField,
                   Description, CreatedBy.Name, CreatedDate, 
                   LastModifiedBy.Name, LastModifiedDate,
                   ManageableState, NamespacePrefix
            FROM ValidationRule 
            ORDER BY EntityDefinition.QualifiedApiName, DeveloperName
            """
        ])
        
        if not validation_data or not validation_data.get('result', {}).get('records'):
            print("   ⚠️ No validation rules found")
            return 0
        
        rules = validation_data['result']['records']
        print(f"   Found {len(rules)} validation rules to process")
        
        inserted_count = 0
        
        for rule in rules:
            try:
                rule_record = {
                    "organization_id": self.org_id,
                    "full_name": rule.get("DeveloperName"),
                    "display_name": rule.get("MasterLabel"),
                    "salesforce_id": rule.get("Id"),
                    "object_name": rule.get("EntityDefinition", {}).get("QualifiedApiName") if rule.get("EntityDefinition") else None,
                    "is_active": rule.get("IsActive", False),
                    "validation_formula": rule.get("ValidationFormula"),
                    "error_message": rule.get("ErrorMessage"),
                    "error_display_field": rule.get("ErrorDisplayField"),
                    "description": rule.get("Description"),
                    "created_by_name": rule.get("CreatedBy", {}).get("Name") if rule.get("CreatedBy") else None,
                    "created_date": rule.get("CreatedDate"),
                    "last_modified_by_name": rule.get("LastModifiedBy", {}).get("Name") if rule.get("LastModifiedBy") else None,
                    "last_modified_date": rule.get("LastModifiedDate"),
                    "manageable_state": rule.get("ManageableState"),
                    "namespace_prefix": rule.get("NamespacePrefix"),
                    "raw_metadata": rule
                }
                
                # Remove None values
                rule_record = {k: v for k, v in rule_record.items() if v is not None}
                
                # Insert into salesforce_validation_rules table
                result = self.supabase.client.table("salesforce_validation_rules").upsert(
                    rule_record,
                    on_conflict="organization_id,object_name,full_name"
                ).execute()
                
                if result.data:
                    inserted_count += 1
                    object_name = rule.get("EntityDefinition", {}).get("QualifiedApiName", "Unknown")
                    print(f"   ✅ {object_name}.{rule.get('DeveloperName')}")
                
            except Exception as e:
                print(f"   ❌ Error processing validation rule {rule.get('DeveloperName')}: {e}")
        
        print(f"\n   📊 VALIDATION RULES SUMMARY: {inserted_count}/{len(rules)} rules inserted")
        return inserted_count

    def extract_apex_classes(self) -> int:
        """Extract Apex classes into salesforce_apex_classes table."""
        print("\n📊 EXTRACTING APEX CLASSES")
        print("=" * 50)
        
        # Get Apex classes
        apex_data = self.run_sf_command([
            "data", "query",
            "--query", """
            SELECT Id, Name, ApiVersion, Status, LengthWithoutComments,
                   BodyCrc, CreatedBy.Name, CreatedDate,
                   LastModifiedBy.Name, LastModifiedDate,
                   ManageableState, NamespacePrefix
            FROM ApexClass 
            ORDER BY Name
            """
        ])
        
        if not apex_data or not apex_data.get('result', {}).get('records'):
            print("   ⚠️ No Apex classes found")
            return 0
        
        classes = apex_data['result']['records']
        print(f"   Found {len(classes)} Apex classes to process")
        
        inserted_count = 0
        
        for cls in classes:
            try:
                class_record = {
                    "organization_id": self.org_id,
                    "full_name": cls.get("Name"),
                    "salesforce_id": cls.get("Id"),
                    "class_name": cls.get("Name"),
                    "api_version": cls.get("ApiVersion"),
                    "status": cls.get("Status"),
                    "body_crc": cls.get("BodyCrc"),
                    "length_without_comments": cls.get("LengthWithoutComments"),
                    "created_by_name": cls.get("CreatedBy", {}).get("Name") if cls.get("CreatedBy") else None,
                    "created_date": cls.get("CreatedDate"),
                    "last_modified_by_name": cls.get("LastModifiedBy", {}).get("Name") if cls.get("LastModifiedBy") else None,
                    "last_modified_date": cls.get("LastModifiedDate"),
                    "manageable_state": cls.get("ManageableState"),
                    "namespace_prefix": cls.get("NamespacePrefix"),
                    "raw_metadata": cls
                }
                
                # Remove None values
                class_record = {k: v for k, v in class_record.items() if v is not None}
                
                # Insert into salesforce_apex_classes table
                result = self.supabase.client.table("salesforce_apex_classes").upsert(
                    class_record,
                    on_conflict="organization_id,full_name"
                ).execute()
                
                if result.data:
                    inserted_count += 1
                    print(f"   ✅ {cls.get('Name')} - {cls.get('Status')}")
                
            except Exception as e:
                print(f"   ❌ Error processing Apex class {cls.get('Name')}: {e}")
        
        print(f"\n   📊 APEX CLASSES SUMMARY: {inserted_count}/{len(classes)} classes inserted")
        return inserted_count

    def extract_apex_triggers(self) -> int:
        """Extract Apex triggers into salesforce_apex_triggers table."""
        print("\n📊 EXTRACTING APEX TRIGGERS")
        print("=" * 50)
        
        # Get Apex triggers
        trigger_data = self.run_sf_command([
            "data", "query",
            "--query", """
            SELECT Id, Name, TableEnumOrId, ApiVersion, Status,
                   UsageBeforeInsert, UsageAfterInsert, UsageBeforeUpdate, 
                   UsageAfterUpdate, UsageBeforeDelete, UsageAfterDelete, UsageAfterUndelete,
                   BodyCrc, LengthWithoutComments,
                   CreatedBy.Name, CreatedDate, LastModifiedBy.Name, LastModifiedDate,
                   ManageableState, NamespacePrefix
            FROM ApexTrigger 
            ORDER BY TableEnumOrId, Name
            """
        ])
        
        if not trigger_data or not trigger_data.get('result', {}).get('records'):
            print("   ⚠️ No Apex triggers found")
            return 0
        
        triggers = trigger_data['result']['records']
        print(f"   Found {len(triggers)} Apex triggers to process")
        
        inserted_count = 0
        
        for trigger in triggers:
            try:
                trigger_record = {
                    "organization_id": self.org_id,
                    "full_name": trigger.get("Name"),
                    "salesforce_id": trigger.get("Id"),
                    "trigger_name": trigger.get("Name"),
                    "table_enum_or_id": trigger.get("TableEnumOrId"),
                    "api_version": trigger.get("ApiVersion"),
                    "status": trigger.get("Status"),
                    "usage_before_insert": trigger.get("UsageBeforeInsert", False),
                    "usage_after_insert": trigger.get("UsageAfterInsert", False),
                    "usage_before_update": trigger.get("UsageBeforeUpdate", False),
                    "usage_after_update": trigger.get("UsageAfterUpdate", False),
                    "usage_before_delete": trigger.get("UsageBeforeDelete", False),
                    "usage_after_delete": trigger.get("UsageAfterDelete", False),
                    "usage_after_undelete": trigger.get("UsageAfterUndelete", False),
                    "body_crc": trigger.get("BodyCrc"),
                    "length_without_comments": trigger.get("LengthWithoutComments"),
                    "created_by_name": trigger.get("CreatedBy", {}).get("Name") if trigger.get("CreatedBy") else None,
                    "created_date": trigger.get("CreatedDate"),
                    "last_modified_by_name": trigger.get("LastModifiedBy", {}).get("Name") if trigger.get("LastModifiedBy") else None,
                    "last_modified_date": trigger.get("LastModifiedDate"),
                    "manageable_state": trigger.get("ManageableState"),
                    "namespace_prefix": trigger.get("NamespacePrefix"),
                    "raw_metadata": trigger
                }
                
                # Remove None values
                trigger_record = {k: v for k, v in trigger_record.items() if v is not None}
                
                # Insert into salesforce_apex_triggers table
                result = self.supabase.client.table("salesforce_apex_triggers").upsert(
                    trigger_record,
                    on_conflict="organization_id,full_name"
                ).execute()
                
                if result.data:
                    inserted_count += 1
                    events = []
                    if trigger.get("UsageBeforeInsert"): events.append("before insert")
                    if trigger.get("UsageAfterInsert"): events.append("after insert")
                    if trigger.get("UsageBeforeUpdate"): events.append("before update")
                    if trigger.get("UsageAfterUpdate"): events.append("after update")
                    event_str = ", ".join(events) if events else "no events"
                    print(f"   ✅ {trigger.get('TableEnumOrId')}.{trigger.get('Name')} ({event_str})")
                
            except Exception as e:
                print(f"   ❌ Error processing Apex trigger {trigger.get('Name')}: {e}")
        
        print(f"\n   📊 APEX TRIGGERS SUMMARY: {inserted_count}/{len(triggers)} triggers inserted")
        return inserted_count

    def run_extraction(self):
        """Run the complete metadata extraction process."""
        print("🚀 STARTING COMPREHENSIVE METADATA EXTRACTION")
        print("=" * 60)
        print(f"Target Organization: {self.org_id}")
        print(f"Salesforce Org Alias: {self.org_alias}")
        print(f"Timestamp: {datetime.now().isoformat()}")
        
        total_extracted = 0
        
        try:
            # Extract different metadata types
            total_extracted += self.extract_flows()
            total_extracted += self.extract_validation_rules()
            total_extracted += self.extract_apex_classes()
            total_extracted += self.extract_apex_triggers()
            
            print("\n" + "=" * 60)
            print("🎉 EXTRACTION COMPLETE!")
            print(f"   Total metadata items extracted: {total_extracted}")
            print(f"   Target organization: {self.org_id}")
            print(f"   Extraction time: {datetime.now().isoformat()}")
            
            # Show summary
            self.show_extraction_summary()
            
        except Exception as e:
            print(f"\n❌ EXTRACTION FAILED: {e}")
            raise
        finally:
            self.supabase.close()

    def show_extraction_summary(self):
        """Show summary of extracted metadata."""
        print("\n📊 EXTRACTION SUMMARY")
        print("=" * 50)
        
        tables_to_check = [
            'salesforce_flows',
            'salesforce_validation_rules', 
            'salesforce_apex_classes',
            'salesforce_apex_triggers'
        ]
        
        for table in tables_to_check:
            try:
                result = self.supabase.client.table(table).select('*', count='exact').limit(0).execute()
                count = result.count if hasattr(result, 'count') else 0
                print(f"   {table}: {count:,} records")
            except Exception as e:
                print(f"   {table}: Error - {str(e)[:50]}...")

if __name__ == "__main__":
    extractor = NewSchemaMetadataExtractor()
    extractor.run_extraction()

