#!/usr/bin/env python3
"""
Script to analyze Opportunity fields with business context
"""

import requests
import json
import os

def load_business_context():
    """Load the business context from the markdown file."""
    try:
        with open('opportunity_business_context.md', 'r') as f:
            return f.read()
    except FileNotFoundError:
        print("❌ Business context file not found. Please create opportunity_business_context.md first.")
        return None

def get_opportunity_fields():
    """Get all Opportunity fields from the API."""
    try:
        response = requests.get('http://localhost:8000/api/metadata/objects/Opportunity')
        response.raise_for_status()
        fields = response.json()
        print(f"📋 Found {len(fields)} Opportunity fields")
        return fields
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching Opportunity fields: {e}")
        return None

def analyze_fields_with_context(field_ids, context):
    """Trigger contextual analysis for the specified fields."""
    try:
        payload = {
            "field_ids": field_ids,
            "contextual_info": context
        }
        
        response = requests.post(
            'http://localhost:8000/api/analyze/contextual/fields',
            json=payload,
            headers={'Content-Type': 'application/json'}
        )
        response.raise_for_status()
        
        result = response.json()
        print(f"✅ {result['message']}")
        print(f"📊 Context preview: {result['contextual_info']}")
        return result
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error starting analysis: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response: {e.response.text}")
        return None

def main():
    """Main analysis workflow."""
    print("🔍 Starting Opportunity Field Analysis with Business Context")
    print("=" * 60)
    
    # Step 1: Load business context
    context = load_business_context()
    if not context:
        return
    
    print(f"📖 Loaded business context ({len(context)} characters)")
    
    # Step 2: Get Opportunity fields
    fields = get_opportunity_fields()
    if not fields:
        return
    
    # Step 3: Filter fields for analysis (optional - analyze all or specific ones)
    print("\nField Analysis Options:")
    print("1. Analyze ALL Opportunity fields")
    print("2. Analyze only CUSTOM fields (ending with __c)")
    print("3. Analyze only fields without descriptions")
    
    choice = input("Enter your choice (1-3): ").strip()
    
    if choice == "1":
        selected_fields = fields
        print(f"📋 Selected ALL {len(selected_fields)} fields for analysis")
    elif choice == "2":
        selected_fields = [f for f in fields if f.get('is_custom', False)]
        print(f"📋 Selected {len(selected_fields)} custom fields for analysis")
    elif choice == "3":
        selected_fields = [f for f in fields if not f.get('ai_description') and not f.get('description')]
        print(f"📋 Selected {len(selected_fields)} fields without descriptions for analysis")
    else:
        print("❌ Invalid choice. Exiting.")
        return
    
    if not selected_fields:
        print("❌ No fields selected for analysis.")
        return
    
    # Step 4: Extract field IDs
    field_ids = [field['id'] for field in selected_fields]
    
    print(f"\n🚀 Starting contextual analysis for {len(field_ids)} fields...")
    print("Fields to analyze:")
    for field in selected_fields[:10]:  # Show first 10
        print(f"  • {field.get('field_name', 'Unknown')} ({field.get('data_type', 'Unknown')})")
    if len(selected_fields) > 10:
        print(f"  ... and {len(selected_fields) - 10} more")
    
    # Step 5: Start analysis
    result = analyze_fields_with_context(field_ids, context)
    
    if result:
        print("\n✅ Analysis started successfully!")
        print("🔄 Check the analysis status page to monitor progress")
        print("📊 Visit: http://localhost:3000/analysis-status")
    else:
        print("\n❌ Failed to start analysis")

if __name__ == "__main__":
    main()