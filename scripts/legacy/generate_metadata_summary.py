#!/usr/bin/env python3
"""
Generate Metadata Summary for Frontend

This script extracts Salesforce metadata counts and creates a summary
that can be used to update the frontend sidebar with real numbers.
"""

import json
import subprocess
import logging
from datetime import datetime
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MetadataSummaryGenerator:
    """Generate a summary of available Salesforce metadata."""
    
    def __init__(self, org_alias: str = "sandbox"):
        self.org_alias = org_alias
        
        # Define metadata types to check
        self.metadata_types = {
            'Objects': {
                'api_name': 'CustomObject',
                'category': 'Core Business',
                'description': 'Standard and custom objects with field relationships'
            },
            'Flows': {
                'api_name': 'Flow', 
                'category': 'Automation',
                'description': 'Automation workflows and process builders'
            },
            'ValidationRules': {
                'api_name': 'ValidationRule',
                'category': 'Automation', 
                'description': 'Data quality rules and business constraints'
            },
            'ApexClasses': {
                'api_name': 'ApexClass',
                'category': 'Automation',
                'description': 'Custom business logic and integrations'
            },
            'ApexTriggers': {
                'api_name': 'ApexTrigger',
                'category': 'Automation',
                'description': 'Data automation triggers'
            },
            'Profiles': {
                'api_name': 'Profile',
                'category': 'Security',
                'description': 'User profiles and system-wide permissions'
            },
            'PermissionSets': {
                'api_name': 'PermissionSet',
                'category': 'Security',
                'description': 'Granular permission sets'
            },
            'Layouts': {
                'api_name': 'Layout',
                'category': 'User Experience',
                'description': 'Page layouts and field visibility'
            },
            'ListViews': {
                'api_name': 'ListView',
                'category': 'User Experience',
                'description': 'List views and data access patterns'
            },
            'CustomApplications': {
                'api_name': 'CustomApplication',
                'category': 'User Experience',
                'description': 'Custom apps and navigation'
            },
            'WorkflowRules': {
                'api_name': 'WorkflowRule',
                'category': 'Automation',
                'description': 'Legacy workflow automation rules'
            },
            'ConnectedApps': {
                'api_name': 'ConnectedApp',
                'category': 'Integration',
                'description': 'External system integrations'
            },
            'Reports': {
                'api_name': 'Report',
                'category': 'Analytics',
                'description': 'Business intelligence reports'
            },
            'Dashboards': {
                'api_name': 'Dashboard',
                'category': 'Analytics', 
                'description': 'Executive dashboards and metrics'
            }
        }
    
    def extract_metadata_count(self, metadata_type: str) -> int:
        """Get count of metadata items for a specific type."""
        try:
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
                return len(items)
            else:
                return 0
                
        except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
            logger.warning(f"Failed to extract {metadata_type}: {e}")
            return 0
    
    def generate_summary(self) -> Dict[str, Any]:
        """Generate comprehensive metadata summary."""
        logger.info("🔍 Scanning Salesforce metadata...")
        
        summary = {
            'generated_at': datetime.now().isoformat(),
            'org_alias': self.org_alias,
            'metadata_types': {},
            'categories': {},
            'totals': {
                'total_types': 0,
                'total_items': 0,
                'available_types': 0
            }
        }
        
        for display_name, config in self.metadata_types.items():
            logger.info(f"📊 Checking {display_name}...")
            
            count = self.extract_metadata_count(config['api_name'])
            
            # Store metadata type info
            summary['metadata_types'][display_name] = {
                'api_name': config['api_name'],
                'category': config['category'],
                'description': config['description'],
                'count': count,
                'status': 'ready' if count > 0 else 'empty'
            }
            
            # Update category totals
            category = config['category']
            if category not in summary['categories']:
                summary['categories'][category] = {
                    'types': 0,
                    'items': 0,
                    'available_types': 0
                }
            
            summary['categories'][category]['types'] += 1
            summary['categories'][category]['items'] += count
            if count > 0:
                summary['categories'][category]['available_types'] += 1
            
            # Update totals
            summary['totals']['total_types'] += 1
            summary['totals']['total_items'] += count
            if count > 0:
                summary['totals']['available_types'] += 1
            
            logger.info(f"✅ {display_name}: {count} items")
        
        return summary
    
    def print_summary(self, summary: Dict[str, Any]):
        """Print a formatted summary to console."""
        logger.info(f"\n📋 METADATA SUMMARY for {summary['org_alias']}:")
        logger.info(f"   Generated: {summary['generated_at']}")
        logger.info(f"   Total Types: {summary['totals']['total_types']}")
        logger.info(f"   Available Types: {summary['totals']['available_types']}")
        logger.info(f"   Total Items: {summary['totals']['total_items']:,}")
        
        logger.info(f"\n📊 BY CATEGORY:")
        for category, data in summary['categories'].items():
            logger.info(f"   {category}:")
            logger.info(f"     Types: {data['available_types']}/{data['types']}")
            logger.info(f"     Items: {data['items']:,}")
        
        logger.info(f"\n📈 TOP METADATA TYPES:")
        # Sort by count
        sorted_types = sorted(
            summary['metadata_types'].items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )
        
        for name, data in sorted_types[:10]:
            if data['count'] > 0:
                logger.info(f"   • {name}: {data['count']:,} items")
    
    def save_summary(self, summary: Dict[str, Any], filename: str = "salesforce_metadata_summary.json"):
        """Save summary to JSON file."""
        with open(filename, 'w') as f:
            json.dump(summary, f, indent=2)
        logger.info(f"💾 Summary saved to {filename}")

def main():
    """Main execution function."""
    try:
        generator = MetadataSummaryGenerator(org_alias="sandbox")
        summary = generator.generate_summary()
        
        # Print summary to console
        generator.print_summary(summary)
        
        # Save to file
        generator.save_summary(summary)
        
        # Also save a simplified version for frontend use
        frontend_summary = {
            'totals': summary['totals'],
            'categories': summary['categories'],
            'metadata_counts': {
                name: data['count'] 
                for name, data in summary['metadata_types'].items()
            }
        }
        
        with open('frontend_metadata_summary.json', 'w') as f:
            json.dump(frontend_summary, f, indent=2)
        
        logger.info("🎉 Metadata summary generation completed!")
        return 0
        
    except Exception as e:
        logger.error(f"💥 Summary generation failed: {e}")
        return 1

if __name__ == "__main__":
    exit(0 if main() == 0 else 1)

