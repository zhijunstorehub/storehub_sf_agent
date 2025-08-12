"""
Salesforce Data Service for fetching live data samples.
Provides real data examples to enhance AI responses with actual field values.
"""

import logging
import json
import subprocess
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class SalesforceDataService:
    """Service for fetching live data samples from Salesforce."""
    
    def __init__(self, org_alias: str = 'sandbox'):
        self.org_alias = org_alias
        self.cache = {}  # Simple cache for repeated queries
        
    def get_object_data_sample(self, object_name: str, fields: List[str] = None, limit: int = 5) -> Dict:
        """
        Get sample data from a Salesforce object.
        
        Args:
            object_name: Name of the Salesforce object
            fields: List of field names to include (if None, gets common fields)
            limit: Number of records to fetch
            
        Returns:
            Dict containing sample records and metadata
        """
        try:
            # Build SOQL query
            if not fields:
                fields = self._get_common_fields_for_object(object_name)
            
            # Limit fields to avoid query complexity
            fields = fields[:10]  # Max 10 fields for samples
            
            # Build SOQL query
            soql = f"SELECT {', '.join(fields)} FROM {object_name} LIMIT {limit}"
            
            # Execute query using Salesforce CLI
            result = self._execute_soql_query(soql)
            
            if result and 'records' in result:
                return {
                    "object_name": object_name,
                    "sample_count": len(result['records']),
                    "fields": fields,
                    "records": result['records'],
                    "query": soql,
                    "fetched_at": datetime.now().isoformat()
                }
            else:
                return {
                    "object_name": object_name,
                    "sample_count": 0,
                    "fields": fields,
                    "records": [],
                    "error": "No records found or query failed"
                }
                
        except Exception as e:
            logger.error(f"Error fetching data sample for {object_name}: {e}")
            return {
                "object_name": object_name,
                "sample_count": 0,
                "fields": fields or [],
                "records": [],
                "error": str(e)
            }
    
    def get_field_value_examples(self, object_name: str, field_name: str, limit: int = 10) -> Dict:
        """
        Get example values for a specific field.
        
        Args:
            object_name: Name of the Salesforce object
            field_name: Name of the field
            limit: Number of unique values to fetch
            
        Returns:
            Dict containing unique field values and statistics
        """
        try:
            # Build SOQL query for field values
            soql = f"SELECT {field_name}, COUNT(Id) frequency FROM {object_name} WHERE {field_name} != null GROUP BY {field_name} ORDER BY COUNT(Id) DESC LIMIT {limit}"
            
            result = self._execute_soql_query(soql)
            
            if result and 'records' in result:
                values = []
                for record in result['records']:
                    values.append({
                        "value": record.get(field_name),
                        "frequency": record.get('frequency', 0)
                    })
                
                return {
                    "object_name": object_name,
                    "field_name": field_name,
                    "unique_values": len(values),
                    "examples": values,
                    "fetched_at": datetime.now().isoformat()
                }
            else:
                return {
                    "object_name": object_name,
                    "field_name": field_name,
                    "unique_values": 0,
                    "examples": [],
                    "error": "No data found for field"
                }
                
        except Exception as e:
            logger.error(f"Error fetching field examples for {object_name}.{field_name}: {e}")
            return {
                "object_name": object_name,
                "field_name": field_name,
                "unique_values": 0,
                "examples": [],
                "error": str(e)
            }
    
    def get_object_statistics(self, object_name: str) -> Dict:
        """
        Get basic statistics about an object.
        
        Args:
            object_name: Name of the Salesforce object
            
        Returns:
            Dict containing object statistics
        """
        try:
            # Get record count
            count_query = f"SELECT COUNT() FROM {object_name}"
            count_result = self._execute_soql_query(count_query)
            
            record_count = 0
            if count_result and 'totalSize' in count_result:
                record_count = count_result['totalSize']
            
            # Get recent activity (last modified)
            recent_query = f"SELECT LastModifiedDate FROM {object_name} ORDER BY LastModifiedDate DESC LIMIT 1"
            recent_result = self._execute_soql_query(recent_query)
            
            last_modified = None
            if recent_result and 'records' in recent_result and len(recent_result['records']) > 0:
                last_modified = recent_result['records'][0].get('LastModifiedDate')
            
            return {
                "object_name": object_name,
                "total_records": record_count,
                "last_modified": last_modified,
                "has_data": record_count > 0,
                "fetched_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error fetching statistics for {object_name}: {e}")
            return {
                "object_name": object_name,
                "total_records": 0,
                "last_modified": None,
                "has_data": False,
                "error": str(e)
            }
    
    def _execute_soql_query(self, soql: str) -> Optional[Dict]:
        """Execute a SOQL query using Salesforce CLI."""
        try:
            # Use Salesforce CLI to execute query
            command = [
                'sf', 'data', 'query',
                '--query', soql,
                '--target-org', self.org_alias,
                '--json'
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                response = json.loads(result.stdout)
                return response.get('result', {})
            else:
                logger.error(f"SOQL query failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error executing SOQL query: {e}")
            return None
    
    def get_comprehensive_data_analysis(self, object_name: str) -> Dict[str, Any]:
        """
        Get comprehensive data analysis for an object including:
        - Record counts, data patterns, field usage statistics
        """
        try:
            analysis = {
                "object_name": object_name,
                "analysis_timestamp": datetime.now().isoformat(),
                "record_statistics": {},
                "field_analysis": {},
                "data_quality": {},
                "usage_patterns": {}
            }
            
            # Get basic statistics
            stats = self.get_object_statistics(object_name)
            analysis["record_statistics"] = stats
            
            if not stats.get("has_data", False):
                analysis["status"] = "no_data"
                return analysis
            
            # Get field usage analysis
            field_usage = self._analyze_field_usage(object_name)
            analysis["field_analysis"] = field_usage
            
            # Get data quality metrics
            quality_metrics = self._analyze_data_quality(object_name)
            analysis["data_quality"] = quality_metrics
            
            # Get usage patterns
            usage_patterns = self._analyze_usage_patterns(object_name)
            analysis["usage_patterns"] = usage_patterns
            
            analysis["status"] = "success"
            return analysis
            
        except Exception as e:
            logger.error(f"Error in comprehensive data analysis for {object_name}: {e}")
            return {
                "object_name": object_name,
                "status": "error",
                "error": str(e),
                "analysis_timestamp": datetime.now().isoformat()
            }
    
    def _analyze_field_usage(self, object_name: str) -> Dict[str, Any]:
        """Analyze how fields are actually being used in the data."""
        try:
            # Get object description to know all fields
            describe_result = self._get_object_describe(object_name)
            if not describe_result:
                return {"error": "Could not describe object"}
            
            fields = describe_result.get("fields", [])
            field_analysis = {}
            
            # Analyze first 20 fields for performance
            for field in fields[:20]:
                field_name = field.get("name")
                if not field_name:
                    continue
                
                try:
                    # Get field statistics
                    field_stats = self._get_field_statistics(object_name, field_name, field.get("type"))
                    field_analysis[field_name] = field_stats
                except Exception as e:
                    logger.warning(f"Could not analyze field {field_name}: {e}")
                    field_analysis[field_name] = {"error": str(e)}
            
            return {
                "total_fields_analyzed": len(field_analysis),
                "field_statistics": field_analysis
            }
            
        except Exception as e:
            logger.error(f"Error analyzing field usage for {object_name}: {e}")
            return {"error": str(e)}
    
    def _get_field_statistics(self, object_name: str, field_name: str, field_type: str) -> Dict[str, Any]:
        """Get statistics for a specific field."""
        try:
            stats = {}
            
            # Count non-null values
            null_count_query = f"SELECT COUNT() FROM {object_name} WHERE {field_name} = null LIMIT 1"
            total_count_query = f"SELECT COUNT() FROM {object_name} LIMIT 1"
            
            # Get total records
            total_result = self._execute_soql_query(total_count_query)
            if total_result and 'totalSize' in total_result:
                stats['total_records'] = total_result['totalSize']
            
            # Get unique value count for certain field types
            if field_type in ['picklist', 'string', 'textarea'] and stats.get('total_records', 0) > 0:
                unique_query = f"SELECT {field_name}, COUNT(Id) cnt FROM {object_name} WHERE {field_name} != null GROUP BY {field_name} LIMIT 10"
                unique_result = self._execute_soql_query(unique_query)
                if unique_result and 'records' in unique_result:
                    stats['unique_values'] = len(unique_result['records'])
                    stats['top_values'] = [
                        {
                            'value': record.get(field_name),
                            'count': record.get('cnt', 0)
                        }
                        for record in unique_result['records'][:5]
                    ]
            
            # Get min/max for numeric and date fields
            if field_type in ['number', 'currency', 'percent', 'date', 'datetime']:
                minmax_query = f"SELECT MIN({field_name}) min_val, MAX({field_name}) max_val FROM {object_name}"
                minmax_result = self._execute_soql_query(minmax_query)
                if minmax_result and 'records' in minmax_result and minmax_result['records']:
                    record = minmax_result['records'][0]
                    stats['min_value'] = record.get('min_val')
                    stats['max_value'] = record.get('max_val')
            
            return stats
            
        except Exception as e:
            logger.warning(f"Error getting statistics for {object_name}.{field_name}: {e}")
            return {"error": str(e)}
    
    def _analyze_data_quality(self, object_name: str) -> Dict[str, Any]:
        """Analyze data quality metrics."""
        try:
            quality_metrics = {
                "duplicate_analysis": self._check_for_duplicates(object_name),
                "completeness_score": self._calculate_completeness(object_name),
                "data_age_analysis": self._analyze_data_age(object_name)
            }
            return quality_metrics
        except Exception as e:
            logger.error(f"Error analyzing data quality for {object_name}: {e}")
            return {"error": str(e)}
    
    def _check_for_duplicates(self, object_name: str) -> Dict[str, Any]:
        """Check for potential duplicate records."""
        try:
            # Simple duplicate check based on Name field if it exists
            duplicate_query = f"""
                SELECT Name, COUNT(Id) cnt 
                FROM {object_name} 
                WHERE Name != null 
                GROUP BY Name 
                HAVING COUNT(Id) > 1 
                LIMIT 5
            """
            
            result = self._execute_soql_query(duplicate_query)
            if result and 'records' in result:
                return {
                    "potential_duplicates_found": len(result['records']),
                    "sample_duplicates": result['records']
                }
            return {"potential_duplicates_found": 0}
            
        except Exception as e:
            # Object might not have Name field
            return {"note": "Could not analyze duplicates", "error": str(e)}
    
    def _calculate_completeness(self, object_name: str) -> Dict[str, Any]:
        """Calculate data completeness score."""
        try:
            # Get required fields and check their population
            describe_result = self._get_object_describe(object_name)
            if not describe_result:
                return {"error": "Could not describe object"}
            
            required_fields = [
                field['name'] for field in describe_result.get('fields', [])
                if not field.get('nillable', True) and field.get('name') not in ['Id', 'CreatedDate', 'LastModifiedDate']
            ]
            
            if not required_fields:
                return {"completeness_score": 1.0, "note": "No user-defined required fields"}
            
            # Check first few required fields
            completeness_scores = []
            for field in required_fields[:5]:
                try:
                    query = f"SELECT COUNT() total, COUNT({field}) populated FROM {object_name}"
                    result = self._execute_soql_query(query)
                    if result and 'records' in result and result['records']:
                        record = result['records'][0]
                        total = record.get('total', 0)
                        populated = record.get('populated', 0)
                        if total > 0:
                            completeness_scores.append(populated / total)
                except Exception:
                    continue
            
            if completeness_scores:
                avg_completeness = sum(completeness_scores) / len(completeness_scores)
                return {
                    "completeness_score": round(avg_completeness, 3),
                    "fields_analyzed": len(completeness_scores),
                    "required_fields_count": len(required_fields)
                }
            
            return {"completeness_score": None, "note": "Could not calculate completeness"}
            
        except Exception as e:
            logger.error(f"Error calculating completeness for {object_name}: {e}")
            return {"error": str(e)}
    
    def _analyze_data_age(self, object_name: str) -> Dict[str, Any]:
        """Analyze how old the data is."""
        try:
            query = f"""
                SELECT 
                    MIN(CreatedDate) oldest_record,
                    MAX(CreatedDate) newest_record,
                    MAX(LastModifiedDate) last_modified
                FROM {object_name}
            """
            
            result = self._execute_soql_query(query)
            if result and 'records' in result and result['records']:
                record = result['records'][0]
                return {
                    "oldest_record": record.get('oldest_record'),
                    "newest_record": record.get('newest_record'), 
                    "last_modified": record.get('last_modified')
                }
            
            return {"note": "No date analysis available"}
            
        except Exception as e:
            return {"error": str(e)}
    
    def _analyze_usage_patterns(self, object_name: str) -> Dict[str, Any]:
        """Analyze how the object is being used."""
        try:
            patterns = {}
            
            # Creation patterns (records created over time)
            creation_query = f"""
                SELECT CALENDAR_YEAR(CreatedDate) year, CALENDAR_MONTH(CreatedDate) month, COUNT(Id) cnt 
                FROM {object_name} 
                WHERE CreatedDate = LAST_N_MONTHS:12 
                GROUP BY CALENDAR_YEAR(CreatedDate), CALENDAR_MONTH(CreatedDate) 
                ORDER BY CALENDAR_YEAR(CreatedDate) DESC, CALENDAR_MONTH(CreatedDate) DESC 
                LIMIT 12
            """
            
            creation_result = self._execute_soql_query(creation_query)
            if creation_result and 'records' in creation_result:
                patterns['creation_trends'] = creation_result['records']
            
            # Owner/user patterns if object has OwnerId
            try:
                owner_query = f"SELECT Owner.Name, COUNT(Id) cnt FROM {object_name} GROUP BY Owner.Name ORDER BY COUNT(Id) DESC LIMIT 5"
                owner_result = self._execute_soql_query(owner_query)
                if owner_result and 'records' in owner_result:
                    patterns['top_owners'] = owner_result['records']
            except Exception:
                # Object might not have OwnerId field
                pass
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error analyzing usage patterns for {object_name}: {e}")
            return {"error": str(e)}
    
    def _get_object_describe(self, object_name: str) -> Optional[Dict]:
        """Get object description using Salesforce CLI."""
        try:
            cmd = [
                "sf", "sobject", "describe",
                "--sobject", object_name,
                "--target-org", self.org_alias,
                "--json"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise Exception(f"SF CLI error: {result.stderr}")
            
            data = json.loads(result.stdout)
            return data.get("result")
            
        except Exception as e:
            logger.error(f"Error describing object {object_name}: {e}")
            return None
    
    def _get_common_fields_for_object(self, object_name: str) -> List[str]:
        """Get common fields for an object based on its type."""
        
        # Standard fields that most objects have
        common_fields = ['Id', 'Name']
        
        # Object-specific common fields
        object_fields = {
            'Account': ['Id', 'Name', 'Type', 'Industry', 'BillingCity', 'Phone'],
            'Contact': ['Id', 'Name', 'Email', 'Phone', 'Title', 'AccountId'],
            'Opportunity': ['Id', 'Name', 'Amount', 'StageName', 'CloseDate', 'AccountId'],
            'Lead': ['Id', 'Name', 'Email', 'Company', 'Status', 'LeadSource'],
            'Case': ['Id', 'CaseNumber', 'Subject', 'Status', 'Priority', 'Origin'],
            'Quote': ['Id', 'Name', 'Status', 'GrandTotal', 'OpportunityId'],
            'Order': ['Id', 'OrderNumber', 'Status', 'TotalAmount', 'AccountId'],
            'Product2': ['Id', 'Name', 'ProductCode', 'IsActive', 'Family'],
            'Pricebook2': ['Id', 'Name', 'IsActive', 'IsStandard'],
        }
        
        return object_fields.get(object_name, common_fields)
    
    def get_relationship_data_sample(self, parent_object: str, child_object: str, relationship_field: str) -> Dict:
        """
        Get sample data showing relationships between objects.
        
        Args:
            parent_object: Parent object name (e.g., 'Account')
            child_object: Child object name (e.g., 'Contact')
            relationship_field: Field that links them (e.g., 'AccountId')
            
        Returns:
            Dict showing relationship examples
        """
        try:
            # Get sample parent records with child counts
            parent_fields = self._get_common_fields_for_object(parent_object)[:3]
            
            soql = f"""
            SELECT {', '.join(parent_fields)}, 
                   (SELECT Id FROM {child_object}s LIMIT 3) 
            FROM {parent_object} 
            WHERE Id IN (
                SELECT {relationship_field} 
                FROM {child_object} 
                WHERE {relationship_field} != null 
                LIMIT 5
            )
            LIMIT 3
            """
            
            result = self._execute_soql_query(soql)
            
            if result and 'records' in result:
                relationships = []
                for parent_record in result['records']:
                    child_records = parent_record.get(f'{child_object}s', {}).get('records', [])
                    relationships.append({
                        "parent": {
                            "object": parent_object,
                            "id": parent_record.get('Id'),
                            "name": parent_record.get('Name', 'N/A')
                        },
                        "children": {
                            "object": child_object,
                            "count": len(child_records),
                            "sample_ids": [r.get('Id') for r in child_records]
                        }
                    })
                
                return {
                    "relationship": f"{parent_object} -> {child_object}",
                    "field": relationship_field,
                    "examples": relationships,
                    "fetched_at": datetime.now().isoformat()
                }
            else:
                return {
                    "relationship": f"{parent_object} -> {child_object}",
                    "field": relationship_field,
                    "examples": [],
                    "error": "No relationship data found"
                }
                
        except Exception as e:
            logger.error(f"Error fetching relationship data: {e}")
            return {
                "relationship": f"{parent_object} -> {child_object}",
                "field": relationship_field,
                "examples": [],
                "error": str(e)
            }