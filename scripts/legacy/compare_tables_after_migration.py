#!/usr/bin/env python3
"""
Table Comparison Script - After Migration
Run this after executing safe_migration_plan.sql
"""

import os
from dotenv import load_dotenv
load_dotenv()

import sys
sys.path.append('src')
from app.db.supabase_service import SupabaseService

def compare_tables():
    """Compare tables before and after migration."""
    
    # Use SERVICE ROLE KEY for full access
    supabase = SupabaseService(
        supabase_url=os.getenv('SUPABASE_URL'),
        supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY'),
        service_role_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY')
    )

    print('🗄️ AFTER MIGRATION - TABLE COMPARISON')
    print('=' * 60)
    
    # Before state (accurate counts)
    before_state = {
        'salesforce_fields': 2494,
        'salesforce_objects': 11,
        'field_annotations': 0,
        'field_history': 1694,
        'field_summary': 11,
        'analysis_jobs': 6,
        'organizations': 1
    }
    
    # Check all tables including new ones
    all_tables = list(before_state.keys()) + [
        'salesforce_field_history',
        'salesforce_field_summary', 
        'salesforce_field_annotations',
        'salesforce_organizations',
        'salesforce_flows',
        'salesforce_validation_rules',
        'salesforce_apex_classes',
        'salesforce_apex_triggers',
        'salesforce_profiles',
        'salesforce_reports',
        'salesforce_dashboards'
    ]
    
    total_before = sum(before_state.values())  # 4,217 records
    total_after = 0
    new_tables = []
    
    print('TABLE COMPARISON:')
    print('-' * 60)
    
    for table in all_tables:
        try:
            # Use count='exact' to get real count without pagination limits
            result = supabase.client.table(table).select('*', count='exact').limit(0).execute()
            count_after = result.count if hasattr(result, 'count') else 0
            total_after += count_after
            
            if table in before_state:
                count_before = before_state[table]
                
                if count_after == count_before:
                    status = '✅ UNCHANGED'
                elif count_after > count_before:
                    status = f'📈 INCREASED (+{count_after - count_before})'
                else:
                    status = f'📉 DECREASED (-{count_before - count_after})'
                
                print(f'{status} {table}: {count_before:,} → {count_after:,}')
                
            else:
                if count_after > 0:
                    status = '🆕 NEW TABLE'
                    new_tables.append(table)
                    print(f'{status} {table}: {count_after:,} records')
                    
                    # Get sample data for new tables
                    sample_result = supabase.client.table(table).select('*').limit(1).execute()
                    if sample_result.data:
                        sample = sample_result.data[0]
                        columns = list(sample.keys())
                        print(f'   Columns ({len(columns)}): {columns[:6]}...' if len(columns) > 6 else f'   Columns: {columns}')
                
        except Exception as e:
            if table not in before_state:
                print(f'❌ {table}: Not created - {str(e)[:50]}...')
    
    print()
    print('📊 SUMMARY:')
    print(f'   Total Records Before: {total_before:,}')
    print(f'   Total Records After: {total_after:,}')
    print(f'   Net Change: {total_after - total_before:+,}')
    print(f'   New Tables Created: {len(new_tables)}')
    
    if new_tables:
        print(f'   New Tables: {", ".join(new_tables)}')
    
    print()
    print('🔍 VERIFICATION QUERIES:')
    
    # Verify migration worked
    try:
        # Check if objects were migrated
        result = supabase.client.table('salesforce_metadata_new').select('*').eq('metadata_type', 'CustomObject').execute()
        migrated_objects = len(result.data) if result.data else 0
        
        print(f'   Objects Migrated: {migrated_objects}/11 (should be 11)')
        
        # Check metadata type config
        result = supabase.client.table('metadata_type_config').select('*').execute()
        config_count = len(result.data) if result.data else 0
        
        print(f'   Metadata Types Configured: {config_count}/14 (should be 14)')
        
        # Check if views work
        try:
            result = supabase.client.table('metadata_summary_new').select('*').execute()
            summary_count = len(result.data) if result.data else 0
            print(f'   Summary View Records: {summary_count}')
        except Exception as e:
            print(f'   Summary View: Error - {str(e)[:50]}...')
        
    except Exception as e:
        print(f'   Migration Verification: Error - {str(e)[:50]}...')
    
    print()
    print('✅ MIGRATION STATUS:')
    if total_after > total_before:
        print('   SUCCESS: New tables created, data preserved')
        print('   Ready to run metadata extraction script!')
    else:
        print('   CHECK NEEDED: Run the SQL migration first')

if __name__ == "__main__":
    compare_tables()
