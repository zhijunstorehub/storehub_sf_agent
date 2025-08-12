"""
Relationship Intelligence Service for mapping object relationships and dependencies.
Builds a comprehensive understanding of how Salesforce objects connect and depend on each other.
"""

import logging
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class RelationshipType(Enum):
    LOOKUP = "lookup"
    MASTER_DETAIL = "master_detail"
    EXTERNAL_LOOKUP = "external_lookup"
    HIERARCHY = "hierarchy"

@dataclass
class ObjectRelationship:
    """Represents a relationship between two objects."""
    from_object: str
    to_object: str
    field_name: str
    relationship_type: RelationshipType
    relationship_name: str
    cascade_delete: bool = False
    restricted_delete: bool = False

@dataclass
class RelationshipMap:
    """Complete relationship map for an organization."""
    relationships: List[ObjectRelationship]
    object_hierarchy: Dict[str, List[str]]  # Parent -> Children
    dependency_chains: List[List[str]]  # Chains of dependent objects

class RelationshipIntelligenceService:
    """Service for analyzing and mapping object relationships."""
    
    def __init__(self):
        self.relationship_cache = {}
        self.known_standard_relationships = self._build_standard_relationships()
    
    def analyze_object_relationships(self, objects_metadata: List[Dict]) -> RelationshipMap:
        """
        Analyze all object relationships from metadata.
        
        Args:
            objects_metadata: List of object metadata with field information
            
        Returns:
            RelationshipMap containing all discovered relationships
        """
        relationships = []
        
        # Extract relationships from field metadata
        for obj_meta in objects_metadata:
            object_name = obj_meta.get("object_name", "")
            fields = obj_meta.get("fields", [])
            
            for field in fields:
                field_relationships = self._extract_field_relationships(object_name, field)
                relationships.extend(field_relationships)
        
        # Add known standard relationships
        relationships.extend(self.known_standard_relationships)
        
        # Build hierarchy and dependency chains
        hierarchy = self._build_object_hierarchy(relationships)
        dependency_chains = self._find_dependency_chains(relationships)
        
        return RelationshipMap(
            relationships=relationships,
            object_hierarchy=hierarchy,
            dependency_chains=dependency_chains
        )
    
    def get_object_connections(self, object_name: str, relationship_map: RelationshipMap) -> Dict:
        """
        Get all connections for a specific object.
        
        Args:
            object_name: Name of the object to analyze
            relationship_map: Complete relationship map
            
        Returns:
            Dict containing incoming and outgoing relationships
        """
        incoming = []  # Objects that reference this object
        outgoing = []  # Objects this object references
        
        for rel in relationship_map.relationships:
            if rel.to_object == object_name:
                incoming.append({
                    "from_object": rel.from_object,
                    "field_name": rel.field_name,
                    "type": rel.relationship_type.value,
                    "cascade_delete": rel.cascade_delete
                })
            elif rel.from_object == object_name:
                outgoing.append({
                    "to_object": rel.to_object,
                    "field_name": rel.field_name,
                    "type": rel.relationship_type.value,
                    "relationship_name": rel.relationship_name
                })
        
        return {
            "object_name": object_name,
            "incoming_relationships": incoming,
            "outgoing_relationships": outgoing,
            "total_connections": len(incoming) + len(outgoing),
            "children": relationship_map.object_hierarchy.get(object_name, []),
            "is_parent": len(relationship_map.object_hierarchy.get(object_name, [])) > 0
        }
    
    def find_relationship_path(self, from_object: str, to_object: str, relationship_map: RelationshipMap) -> List[str]:
        """
        Find the shortest relationship path between two objects.
        
        Args:
            from_object: Starting object
            to_object: Target object
            relationship_map: Complete relationship map
            
        Returns:
            List of objects forming the path, or empty list if no path found
        """
        # Build adjacency list
        graph = {}
        for rel in relationship_map.relationships:
            if rel.from_object not in graph:
                graph[rel.from_object] = []
            graph[rel.from_object].append(rel.to_object)
        
        # BFS to find shortest path
        queue = [(from_object, [from_object])]
        visited = set()
        
        while queue:
            current_obj, path = queue.pop(0)
            
            if current_obj == to_object:
                return path
            
            if current_obj in visited:
                continue
            
            visited.add(current_obj)
            
            for neighbor in graph.get(current_obj, []):
                if neighbor not in visited:
                    queue.append((neighbor, path + [neighbor]))
        
        return []  # No path found
    
    def get_impact_analysis(self, object_name: str, relationship_map: RelationshipMap) -> Dict:
        """
        Analyze the impact of changes to an object.
        
        Args:
            object_name: Object to analyze impact for
            relationship_map: Complete relationship map
            
        Returns:
            Dict containing impact analysis
        """
        # Find all objects that would be affected by changes
        directly_affected = []
        indirectly_affected = []
        
        # Direct impact - objects that reference this one
        for rel in relationship_map.relationships:
            if rel.to_object == object_name:
                impact_type = "CASCADE DELETE" if rel.cascade_delete else "RESTRICTED DELETE" if rel.restricted_delete else "REFERENCE"
                directly_affected.append({
                    "object": rel.from_object,
                    "field": rel.field_name,
                    "impact_type": impact_type,
                    "severity": "HIGH" if rel.cascade_delete else "MEDIUM" if rel.restricted_delete else "LOW"
                })
        
        # Indirect impact - follow the chain
        for direct in directly_affected:
            indirect_impacts = self._find_indirect_impacts(direct["object"], relationship_map, visited=set([object_name]))
            indirectly_affected.extend(indirect_impacts)
        
        return {
            "target_object": object_name,
            "direct_impact": directly_affected,
            "indirect_impact": indirectly_affected,
            "total_affected_objects": len(set([d["object"] for d in directly_affected] + [i["object"] for i in indirectly_affected])),
            "risk_level": self._calculate_risk_level(directly_affected, indirectly_affected)
        }
    
    def _extract_field_relationships(self, object_name: str, field_metadata: Dict) -> List[ObjectRelationship]:
        """Extract relationships from a single field's metadata."""
        relationships = []
        
        # Check if field is a reference field
        reference_to = field_metadata.get("reference_to", [])
        if reference_to:
            field_name = field_metadata.get("field_name", "")
            relationship_name = field_metadata.get("relationship_name", "")
            
            # Determine relationship type
            rel_type = RelationshipType.LOOKUP  # Default
            if field_metadata.get("cascade_delete", False):
                rel_type = RelationshipType.MASTER_DETAIL
            elif field_metadata.get("external_id", False):
                rel_type = RelationshipType.EXTERNAL_LOOKUP
            
            for target_object in reference_to:
                relationships.append(ObjectRelationship(
                    from_object=object_name,
                    to_object=target_object,
                    field_name=field_name,
                    relationship_type=rel_type,
                    relationship_name=relationship_name,
                    cascade_delete=field_metadata.get("cascade_delete", False),
                    restricted_delete=field_metadata.get("restricted_delete", False)
                ))
        
        return relationships
    
    def _build_standard_relationships(self) -> List[ObjectRelationship]:
        """Build known standard Salesforce relationships."""
        standard_relationships = [
            # Account relationships
            ObjectRelationship("Contact", "Account", "AccountId", RelationshipType.LOOKUP, "Account"),
            ObjectRelationship("Opportunity", "Account", "AccountId", RelationshipType.LOOKUP, "Account"),
            ObjectRelationship("Case", "Account", "AccountId", RelationshipType.LOOKUP, "Account"),
            ObjectRelationship("Order", "Account", "AccountId", RelationshipType.LOOKUP, "Account"),
            ObjectRelationship("Quote", "Account", "AccountId", RelationshipType.LOOKUP, "Account"),
            
            # Contact relationships
            ObjectRelationship("Case", "Contact", "ContactId", RelationshipType.LOOKUP, "Contact"),
            ObjectRelationship("OpportunityContactRole", "Contact", "ContactId", RelationshipType.LOOKUP, "Contact"),
            
            # Opportunity relationships
            ObjectRelationship("OpportunityLineItem", "Opportunity", "OpportunityId", RelationshipType.MASTER_DETAIL, "Opportunity", cascade_delete=True),
            ObjectRelationship("Quote", "Opportunity", "OpportunityId", RelationshipType.LOOKUP, "Opportunity"),
            ObjectRelationship("OpportunityContactRole", "Opportunity", "OpportunityId", RelationshipType.MASTER_DETAIL, "Opportunity", cascade_delete=True),
            
            # Product relationships
            ObjectRelationship("OpportunityLineItem", "Product2", "Product2Id", RelationshipType.LOOKUP, "Product2"),
            ObjectRelationship("PricebookEntry", "Product2", "Product2Id", RelationshipType.MASTER_DETAIL, "Product2", cascade_delete=True),
            ObjectRelationship("OrderItem", "Product2", "Product2Id", RelationshipType.LOOKUP, "Product2"),
            ObjectRelationship("QuoteLineItem", "Product2", "Product2Id", RelationshipType.LOOKUP, "Product2"),
            
            # Pricebook relationships
            ObjectRelationship("PricebookEntry", "Pricebook2", "Pricebook2Id", RelationshipType.MASTER_DETAIL, "Pricebook2", cascade_delete=True),
            ObjectRelationship("Opportunity", "Pricebook2", "Pricebook2Id", RelationshipType.LOOKUP, "Pricebook2"),
            
            # Order relationships  
            ObjectRelationship("OrderItem", "Order", "OrderId", RelationshipType.MASTER_DETAIL, "Order", cascade_delete=True),
            
            # Quote relationships
            ObjectRelationship("QuoteLineItem", "Quote", "QuoteId", RelationshipType.MASTER_DETAIL, "Quote", cascade_delete=True),
        ]
        
        return standard_relationships
    
    def _build_object_hierarchy(self, relationships: List[ObjectRelationship]) -> Dict[str, List[str]]:
        """Build parent-child hierarchy from relationships."""
        hierarchy = {}
        
        for rel in relationships:
            if rel.relationship_type in [RelationshipType.MASTER_DETAIL, RelationshipType.LOOKUP]:
                parent = rel.to_object
                child = rel.from_object
                
                if parent not in hierarchy:
                    hierarchy[parent] = []
                
                if child not in hierarchy[parent]:
                    hierarchy[parent].append(child)
        
        return hierarchy
    
    def _find_dependency_chains(self, relationships: List[ObjectRelationship]) -> List[List[str]]:
        """Find chains of dependent objects."""
        chains = []
        
        # Find master-detail relationships which create strong dependencies
        md_relationships = [r for r in relationships if r.relationship_type == RelationshipType.MASTER_DETAIL]
        
        # Build chains by following master-detail relationships
        processed = set()
        
        for rel in md_relationships:
            if rel.from_object not in processed:
                chain = self._build_dependency_chain(rel.from_object, md_relationships)
                if len(chain) > 1:
                    chains.append(chain)
                    processed.update(chain)
        
        return chains
    
    def _build_dependency_chain(self, start_object: str, md_relationships: List[ObjectRelationship]) -> List[str]:
        """Build a dependency chain starting from an object."""
        chain = [start_object]
        current = start_object
        
        while True:
            # Find if current object is child in any master-detail relationship
            parent_rel = next((r for r in md_relationships if r.from_object == current), None)
            if parent_rel:
                chain.append(parent_rel.to_object)
                current = parent_rel.to_object
            else:
                break
        
        return chain
    
    def _find_indirect_impacts(self, object_name: str, relationship_map: RelationshipMap, visited: Set[str]) -> List[Dict]:
        """Find objects indirectly affected by changes."""
        if object_name in visited:
            return []
        
        visited.add(object_name)
        indirect_impacts = []
        
        for rel in relationship_map.relationships:
            if rel.to_object == object_name and rel.from_object not in visited:
                indirect_impacts.append({
                    "object": rel.from_object,
                    "field": rel.field_name,
                    "impact_type": "INDIRECT",
                    "severity": "LOW"
                })
                
                # Recurse for further indirect impacts
                further_impacts = self._find_indirect_impacts(rel.from_object, relationship_map, visited.copy())
                indirect_impacts.extend(further_impacts)
        
        return indirect_impacts
    
    def _calculate_risk_level(self, direct_impacts: List[Dict], indirect_impacts: List[Dict]) -> str:
        """Calculate overall risk level based on impacts."""
        high_severity_count = len([i for i in direct_impacts if i["severity"] == "HIGH"])
        total_impacts = len(direct_impacts) + len(indirect_impacts)
        
        if high_severity_count > 0:
            return "HIGH"
        elif total_impacts > 5:
            return "MEDIUM"
        elif total_impacts > 0:
            return "LOW"
        else:
            return "MINIMAL"