#!/usr/bin/env python3
"""
Database Setup Script for Salesforce Metadata Tables

This script creates the necessary Supabase tables for storing 
comprehensive Salesforce metadata including analytics data.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from app.db.supabase_service import SupabaseService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_database_tables():
    """Set up all necessary database tables for metadata storage."""
    
    try:
        # Initialize Supabase service
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')  # Use service role for admin operations
        
        if not supabase_url or not supabase_key:
            raise ValueError("Missing Supabase configuration. Please set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY environment variables.")
        
        logger.info("🔧 Initializing Supabase service...")
        supabase = SupabaseService(
            supabase_url=supabase_url,
            supabase_key=supabase_key,
            service_role_key=supabase_key
        )
        
        # Read SQL file
        logger.info("📖 Reading SQL setup file...")
        with open('setup_metadata_tables.sql', 'r') as f:
            sql_content = f.read()
        
        # Split into individual statements
        statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
        
        logger.info(f"🚀 Executing {len(statements)} SQL statements...")
        
        success_count = 0
        error_count = 0
        
        for i, statement in enumerate(statements, 1):
            try:
                # Skip comments and empty statements
                if statement.startswith('--') or statement.startswith('COMMENT') or len(statement) < 10:
                    continue
                
                logger.info(f"⚡ Executing statement {i}/{len(statements)}...")
                
                # Use direct SQL execution for DDL statements
                result = supabase.client.rpc('exec_sql', {'sql': statement}).execute()
                
                if result.data:
                    success_count += 1
                    logger.debug(f"✅ Statement {i} executed successfully")
                else:
                    logger.warning(f"⚠️ Statement {i} returned no data (might be normal for DDL)")
                    success_count += 1
                
            except Exception as e:
                error_count += 1
                logger.error(f"❌ Error executing statement {i}: {e}")
                
                # Try alternative method for table creation
                if 'CREATE TABLE' in statement.upper():
                    logger.info(f"🔄 Trying alternative table creation method...")
                    try:
                        # Extract table creation using PostgreSQL client
                        # This is a fallback - ideally we'd use migrations
                        logger.warning(f"⚠️ Skipping problematic DDL statement")
                    except Exception as e2:
                        logger.error(f"❌ Alternative method also failed: {e2}")
        
        logger.info(f"\n📊 DATABASE SETUP SUMMARY:")
        logger.info(f"   Successful: {success_count}")
        logger.info(f"   Errors: {error_count}")
        logger.info(f"   Total: {len(statements)}")
        
        if error_count == 0:
            logger.info("🎉 Database setup completed successfully!")
        else:
            logger.warning(f"⚠️ Database setup completed with {error_count} errors")
        
        # Test table creation
        logger.info("🧪 Testing table access...")
        try:
            # Test main metadata table
            result = supabase.client.table('salesforce_metadata').select('*').limit(1).execute()
            logger.info("✅ salesforce_metadata table accessible")
            
            # Test metadata type definitions
            result = supabase.client.table('metadata_type_definitions').select('*').limit(5).execute()
            logger.info(f"✅ metadata_type_definitions table accessible ({len(result.data)} definitions)")
            
            # Test analytics tables
            result = supabase.client.table('salesforce_reports_analytics').select('*').limit(1).execute()
            logger.info("✅ salesforce_reports_analytics table accessible")
            
            result = supabase.client.table('salesforce_dashboards_analytics').select('*').limit(1).execute()
            logger.info("✅ salesforce_dashboards_analytics table accessible")
            
        except Exception as e:
            logger.error(f"❌ Table access test failed: {e}")
            logger.info("💡 You may need to manually create tables through Supabase dashboard")
        
        return error_count == 0
        
    except Exception as e:
        logger.error(f"💥 Database setup failed: {e}")
        return False
    finally:
        try:
            supabase.close()
        except:
            pass

def main():
    """Main execution function."""
    logger.info("🗄️ Starting database setup for Salesforce metadata storage...")
    
    success = setup_database_tables()
    
    if success:
        logger.info("\n🎉 Database setup completed successfully!")
        logger.info("📝 You can now run the metadata extraction script.")
        return 0
    else:
        logger.error("\n💥 Database setup failed!")
        logger.info("💡 Please check the logs and try manual table creation if needed.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

