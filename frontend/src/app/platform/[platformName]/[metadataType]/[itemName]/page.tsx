'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { useParams } from 'next/navigation';
import { Search, ChevronDown, Sparkles, Database, ChevronsLeft, ChevronsRight, ChevronUp, BookOpen, Grid3X3, List, X, ExternalLink, FileText, Play, Pause, Copy } from 'lucide-react';
import { useRouter } from 'next/navigation';

import { createClient } from '@/utils/supabase/client';
import BusinessContextModal from '@/app/components/BusinessContextModal';

type Field = {
  id: string;
  field_name: string;
  field_label?: string;
  data_type: string;
  field_type?: string;
  is_custom: boolean;
  description: string | null;
  ai_description: string | null;
  confidence_score?: number;
  needs_review?: boolean;
  field_length?: number;
  is_required?: boolean;
  is_unique?: boolean;
  help_text?: string;
  default_value?: string;
  reference_to?: string[];
  picklist_values?: (string | {value?: string, label?: string, active?: boolean})[];
  precision_digits?: number;
  scale_digits?: number;
  is_formula?: boolean;
  is_auto_number?: boolean;
  is_encrypted?: boolean;
  is_external_id?: boolean;
};

type FlowDetail = {
  id: string;
  fullName: string;
  displayName: string;
  type: string;
  status: 'Active' | 'Inactive';
  processType: string;
  
  // Ownership & Timestamps
  createdBy: string;
  createdDate: string;
  lastModifiedBy: string;
  lastModifiedDate: string;
  
  // Technical Details
  manageableState: 'managed' | 'unmanaged';
  triggerType: string;
  entryConditions: string;
  
  // Additional Flow Metadata
  flowDescription?: string;
  triggeringObject?: string;
  platformEvent?: string;
  recordTriggerType?: string;
  builderType?: string;
  interviewLabel?: string;
  isTemplate?: boolean;
  environment?: string;
  runAsMode?: string;
  namespace?: string;
  
  // Business Context (AI-enhanced)
  aiDescription: string;
  businessPurpose: string;
  businessImpactScore: number;
  processCategory: string;
  
  // Flow Structure
  objectsReferenced: string[];
  fieldsUsed: string[];
  actionsPerformed: string[];
  integrationPoints: string[];
  
  // Analytics
  executionFrequency: string;
  lastExecutionDate: string;
  averageExecutionTime: number;
  successRate: number;
  recentErrors: string[];
  
  // Dependencies
  relatedFlows: string[];
  dependentObjects: string[];
  crossPlatformImpact: string[];
  
  // Technical Content
  xmlContent?: string;
  salesforceId?: string;
  orgAlias?: string;
};

type SortConfig = {
    key: keyof Field;
    direction: 'asc' | 'desc';
};

const ObjectFieldsPage = () => {
  const params = useParams();
  const router = useRouter();
  const { platformName, metadataType, itemName } = params;
  const [fields, setFields] = useState<Field[]>([]);
  const [flow, setFlow] = useState<FlowDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showXmlModal, setShowXmlModal] = useState(false);
  const [selectedItems, setSelectedItems] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState('');
  const [sortConfig, setSortConfig] = useState<SortConfig[]>([
    { key: 'field_name', direction: 'asc' }
  ]);
      const [showNeedsReviewOnly, setShowNeedsReviewOnly] = useState(false);
    const [confidenceFilter, setConfidenceFilter] = useState('all');
  const [selectedDataType, setSelectedDataType] = useState<string>('');
  const [isFilterVisible, setIsFilterVisible] = useState(true);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('list');
  const [selectedField, setSelectedField] = useState<Field | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const supabase = createClient();

  // Generate Salesforce org URL and Flow ID mapping
  const generateSalesforceData = (apiName: string) => {
    // Map known API names to their Salesforce IDs
    const flowIds: { [key: string]: string } = {
      'AM_Post_Onboarding_Complete_Survey': '301Q900000KdKONIA3',
      'Lead_Inbound_2_0': '301Q900000KdKONIA4', // Example ID
      'Account_Assign_BC_as_Owner': '301Q900000KdKONIA5' // Example ID
    };
    
    // TODO: This should come from environment variables or user settings
    const orgAlias = 'storehub--zj.sandbox'; // Current connected org
    
    return {
      salesforceId: flowIds[apiName] || 'UNKNOWN_ID',
      orgAlias: orgAlias,
      salesforceUrl: flowIds[apiName] 
        ? `https://${orgAlias}.lightning.force.com/builder_platform_interaction/flowBuilder.app?flowId=${flowIds[apiName]}`
        : `https://${orgAlias}.lightning.force.com/lightning/setup/Flows/home`
    };
  };

  const generateFlowContext = (flowName: string) => {
    const lowerName = flowName.toLowerCase();
    
    // Analyze flow name to determine context
    if (lowerName.includes('onboarding') && lowerName.includes('survey')) {
      return {
        aiDescription: 'Creates survey tasks for post-onboarding follow-up, ensuring new customers complete feedback surveys after their onboarding process.',
        businessPurpose: 'Automates survey task creation to gather customer feedback and measure onboarding success.',
        processCategory: 'Customer Onboarding',
        businessImpactScore: 7.0,
        objectsReferenced: ['Task'],
        fieldsUsed: ['Subject', 'WhatId'],
        actionsPerformed: ['Create Task'],
        integrationPoints: ['Called by other flows/processes'],
        relatedFlows: ['Onboarding_Process_Flow', 'Customer_Journey_Automation'],
        crossPlatformImpact: ['Survey completion tracked in customer analytics', 'Task creation visible in team dashboards']
      };
    } else if (lowerName.includes('lead') && lowerName.includes('inbound')) {
      return {
        aiDescription: 'Manages inbound lead processing, assignment, and qualification workflows with automated task creation and status updates.',
        businessPurpose: 'Streamlines lead management from initial contact through qualification and assignment to sales teams.',
        processCategory: 'Lead Management',
        businessImpactScore: 9.0,
        objectsReferenced: ['Lead', 'Task', 'User'],
        fieldsUsed: ['Status', 'LeadSource', 'OwnerId', 'Company', 'Email'],
        actionsPerformed: ['Update Lead', 'Create Task', 'Assign Owner', 'Send Notifications'],
        integrationPoints: ['Task assignment system', 'Lead routing queues', 'Email notifications'],
        relatedFlows: ['Lead_Qualification_Flow', 'Lead_Assignment_Flow'],
        crossPlatformImpact: ['Lead data syncs to analytics', 'Task creation impacts team productivity metrics']
      };
    } else if (lowerName.includes('account') && lowerName.includes('assign')) {
      return {
        aiDescription: 'Automates account ownership assignment based on business criteria and territory rules.',
        businessPurpose: 'Ensures proper account ownership and territory alignment for optimal customer management.',
        processCategory: 'Account Management',
        businessImpactScore: 8.0,
        objectsReferenced: ['Account', 'User'],
        fieldsUsed: ['OwnerId', 'Territory__c', 'Account_Type__c'],
        actionsPerformed: ['Update Account Owner', 'Set Territory'],
        integrationPoints: ['Territory management system', 'User assignment rules'],
        relatedFlows: ['Territory_Assignment_Flow', 'Owner_Change_Notification'],
        crossPlatformImpact: ['Account data syncs to CRM analytics', 'Territory changes impact reporting']
      };
    } else {
      // Generic flow context
      return {
        aiDescription: `Automates business processes related to ${flowName.toLowerCase().replace(/_/g, ' ')}, ensuring consistent operations and data quality.`,
        businessPurpose: 'Automates business logic and maintains data consistency across the organization.',
        processCategory: 'Business Automation',
        businessImpactScore: 6.0,
        objectsReferenced: ['Custom Objects'],
        fieldsUsed: ['Standard Fields'],
        actionsPerformed: ['Data Updates'],
        integrationPoints: ['System integrations'],
        relatedFlows: ['Related automation flows'],
        crossPlatformImpact: ['Data consistency across systems']
      };
    }
  };

  const fetchFlowDetail = async () => {
    try {
      setLoading(true);
      
      // Fetch real flow metadata from API
      const response = await fetch(`http://localhost:8000/api/metadata/flows/${itemName}`);
      if (!response.ok) {
        throw new Error('Failed to fetch flow metadata');
      }
      
      const apiData = await response.json();
      if (!apiData.success || !apiData.flow) {
        throw new Error('Flow not found');
      }
      
      const realFlowData = apiData.flow;
      console.log('✅ Real flow data:', realFlowData);
      
      // Generate context based on flow name analysis (keep for business context)
      const flowContext = generateFlowContext(itemName as string);
      const salesforceData = generateSalesforceData(itemName as string);
      
      // For display purposes, create human-readable names  
      const generateDisplayName = (apiName: string) => {
        // Map known API names to their actual labels
        const flowLabels: { [key: string]: string } = {
          'AM_Post_Onboarding_Complete_Survey': 'Account Management - Post Onboarding Complete Survey',
          'Lead_Inbound_2_0': 'Lead (Inbound) 2.0',
          'Account_Assign_BC_as_Owner': 'Account Assign BC as Owner'
        };
        
        return flowLabels[apiName] || apiName.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
      };



      const enhancedFlowDetail: FlowDetail = {
        id: realFlowData.flow_definition_id,
        fullName: realFlowData.name,
        displayName: realFlowData.label || generateDisplayName(itemName as string),
        type: 'Flow',
        status: realFlowData.status as 'Active' | 'Inactive', // Real status from Salesforce!
        processType: realFlowData.process_type,
        
        createdBy: realFlowData.last_modified_by || 'Unknown',
        createdDate: realFlowData.last_modified || new Date().toISOString(),
        lastModifiedBy: realFlowData.last_modified_by || 'Unknown', 
        lastModifiedDate: realFlowData.last_modified || new Date().toISOString(),
        
        manageableState: realFlowData.manageable_state as 'managed' | 'unmanaged' || 'unmanaged',
        triggerType: realFlowData.trigger_type || 'Unknown',
        entryConditions: 'Based on flow trigger configuration',
        
        // Real Flow Metadata from Salesforce!
        flowDescription: realFlowData.description,
        triggeringObject: realFlowData.triggering_object === 'None' ? null : realFlowData.triggering_object,
        platformEvent: null, // TODO: Parse if this is a platform event flow
        recordTriggerType: realFlowData.record_trigger_type,
        builderType: realFlowData.builder || 'Flow Builder',
        interviewLabel: null,
        isTemplate: realFlowData.is_template,
        environment: 'Default',
        runAsMode: 'System Context',
        namespace: realFlowData.namespace_prefix,
        
        // AI-enhanced business context (dynamically generated)
        aiDescription: flowContext.aiDescription,
        businessPurpose: flowContext.businessPurpose,
        businessImpactScore: flowContext.businessImpactScore,
        processCategory: flowContext.processCategory,
        
        objectsReferenced: flowContext.objectsReferenced,
        fieldsUsed: flowContext.fieldsUsed,
        actionsPerformed: flowContext.actionsPerformed,
        integrationPoints: flowContext.integrationPoints,
        
        executionFrequency: 'Analytics pending', // TODO: Query FlowExecutionEvent
        lastExecutionDate: '2024-12-28T10:30:00.000Z', // TODO: Get from FlowInterview
        averageExecutionTime: 0, // TODO: Calculate from Event Monitoring API
        successRate: 0, // TODO: Calculate success rate from FlowExecutionEvent
        recentErrors: ['Real-time analytics not yet implemented'], // TODO: Parse error logs
        
        relatedFlows: flowContext.relatedFlows,
        dependentObjects: flowContext.objectsReferenced,
        crossPlatformImpact: flowContext.crossPlatformImpact,
        
        // Salesforce-specific data
        salesforceId: salesforceData.salesforceId,
        orgAlias: salesforceData.orgAlias,
        
        // Mock XML content - in real implementation, this would come from metadata extraction
        xmlContent: `<?xml version="1.0" encoding="UTF-8"?>
<Flow xmlns="http://soap.sforce.com/2006/04/metadata">
    <apiVersion>58.0</apiVersion>
    <description>Post onboarding survey automation flow</description>
    <label>${(itemName as string).replace(/_/g, ' ')}</label>
    <processType>AutoLaunchedFlow</processType>
    <status>Active</status>
    <start>
        <locationX>176</locationX>
        <locationY>0</locationY>
        <connector>
            <targetReference>Create_Survey_Task</targetReference>
        </connector>
    </start>
    <recordCreates>
        <name>Create_Survey_Task</name>
        <label>Create Survey Task</label>
        <locationX>176</locationX>
        <locationY>276</locationY>
        <inputAssignments>
            <field>Subject</field>
            <value>
                <stringValue>Complete Post-Onboarding Survey</stringValue>
            </value>
        </inputAssignments>
        <inputAssignments>
            <field>WhatId</field>
            <value>
                <elementReference>recordId</elementReference>
            </value>
        </inputAssignments>
        <object>Task</object>
        <storeOutputAutomatically>true</storeOutputAutomatically>
    </recordCreates>
    <variables>
        <name>recordId</name>
        <dataType>String</dataType>
        <isCollection>false</isCollection>
        <isInput>true</isInput>
        <isOutput>false</isOutput>
    </variables>
</Flow>`
      };
      
      setFlow(enhancedFlowDetail);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  const fetchFields = async () => {
    try {
      setLoading(true);
      const response = await fetch(`http://localhost:8000/api/metadata/objects/${itemName}`);
      if (!response.ok) {
        throw new Error('Failed to fetch fields');
      }
      const data = await response.json();
      setFields(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // If this is a flow detail page, handle it differently
    if (metadataType === 'flows') {
      fetchFlowDetail();
      return;
    }

    fetchFields();

    const channel = supabase
      .channel('db-changes')
      .on(
        'postgres_changes',
        { event: 'UPDATE', schema: 'public', table: 'salesforce_fields' },
        (payload) => {
          console.log('Change received!', payload);
          fetchFields();
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [itemName]);

  const requestSort = (key: keyof Field, event: React.MouseEvent) => {
    const isMultiSort = event.shiftKey;

    setSortConfig(prevConfig => {
      const newConfig = [...prevConfig];
      const existingSortIndex = newConfig.findIndex(sort => sort.key === key);

      if (isMultiSort) {
        if (existingSortIndex !== -1) {
          const existingSort = newConfig[existingSortIndex];
          if (existingSort.direction === 'asc') {
            existingSort.direction = 'desc';
          } else {
            newConfig.splice(existingSortIndex, 1);
          }
        } else {
          newConfig.push({ key, direction: 'asc' });
        }
        return newConfig;
      } else {
        if (existingSortIndex !== -1) {
          if (newConfig[existingSortIndex].direction === 'asc') {
            return [{ key, direction: 'desc' }];
          } else {
            return [];
          }
        } else {
          return [{ key, direction: 'asc' }];
        }
      }
    });
  };

    const getSortIndicator = (key: keyof Field) => {
        const sort = sortConfig.find(s => s.key === key);
        if (!sort) return null;

        const indicator = sort.direction === 'asc' ? '▲' : '▼';
        const priority = sortConfig.length > 1 ? sortConfig.findIndex(s => s.key === key) + 1 : '';

        return <span className="sort-indicator">{priority}{indicator}</span>;
    };

  const data = useMemo(() => {
    const filteredData = [...fields].filter(item => {
        const searchMatch = item.field_name.toLowerCase().includes(searchQuery.toLowerCase());
        const reviewMatch = !showNeedsReviewOnly || item.needs_review;
        const dataTypeMatch = !selectedDataType || item.data_type === selectedDataType;
        const confidenceMatch = confidenceFilter === 'all' || 
            (confidenceFilter === 'high' && item.confidence_score && item.confidence_score >= 8) ||
            (confidenceFilter === 'medium' && item.confidence_score && item.confidence_score >= 6 && item.confidence_score < 8) ||
            (confidenceFilter === 'low' && item.confidence_score !== undefined && item.confidence_score < 6);
        return searchMatch && reviewMatch && dataTypeMatch && confidenceMatch;
    });

    if (sortConfig.length > 0) {
        filteredData.sort((a, b) => {
            for (const sort of sortConfig) {
                const { key, direction } = sort;
                const aValue = a[key];
                const bValue = b[key];

                if (aValue === null || aValue === undefined) return 1;
                if (bValue === null || bValue === undefined) return -1;

                if (aValue < bValue) {
                    return direction === 'asc' ? -1 : 1;
                }
                if (aValue > bValue) {
                    return direction === 'asc' ? 1 : -1;
                }
            }
            return 0;
        });
    }

    return filteredData;
    }, [fields, searchQuery, sortConfig, showNeedsReviewOnly, selectedDataType, confidenceFilter]);

  const handleSelectAll = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.checked) {
      setSelectedItems(new Set(data.map(item => item.id)));
    } else {
      setSelectedItems(new Set());
    }
  };

  const handleSelectItem = (id: string) => {
    setSelectedItems(prev => {
      const newSet = new Set(prev);
      if (newSet.has(id)) {
        newSet.delete(id);
      } else {
        newSet.add(id);
      }
      return newSet;
    });
  };

  const availableDataTypes = useMemo(() => {
    const allTypes = fields.map(field => field.data_type);
    return [...new Set(allTypes)];
  }, [fields]);

  const handleDataTypeChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setSelectedDataType(e.target.value);
  };

  const handleRowClick = (item: Field) => {
    setSelectedField(item);
    setIsModalOpen(true);
  };

  const closeModal = () => {
    setIsModalOpen(false);
    setSelectedField(null);
  };

  const [analysisStatus, setAnalysisStatus] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [showContextModal, setShowContextModal] = useState(false);

  const handleAnalyzeSelected = async () => {
    setIsAnalyzing(true);
    setAnalysisStatus('Creating analysis job...');

    try {
      const response = await fetch('http://localhost:8000/api/analysis-jobs', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ field_ids: Array.from(selectedItems) }),
      });

      if (!response.ok) {
        throw new Error('Failed to create analysis job');
      }

      const result = await response.json();
      setAnalysisStatus(result.message);
      router.push('/analysis-status');
    } catch (err) {
      setAnalysisStatus(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleContextualAnalysis = async (context: string, fieldIds: string[]) => {
    setIsAnalyzing(true);
    setAnalysisStatus('Starting contextual analysis...');

    try {
      const response = await fetch('http://localhost:8000/api/analyze/contextual/fields', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          field_ids: fieldIds,
          contextual_info: context
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to start contextual analysis');
      }

      const result = await response.json();
      setAnalysisStatus(result.message);
      router.push('/analysis-status');
    } catch (err) {
      setAnalysisStatus(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setIsAnalyzing(false);
    }
  };

  // If this is a flow detail page, render flow details instead
  if (metadataType === 'flows') {
    return (
      <div className="flow-detail-container">
        {loading && <div className="loading-message">Loading flow details...</div>}
        {error && <div className="error-message">{error}</div>}
        {!loading && !error && flow && (
          <>

            {/* Flow Header */}
            <div className="flow-detail-header">
              <div className="flow-header-main">
                <div className="flow-title-section">
                  <h1 className="flow-title">{flow.displayName}</h1>
                  <p className="flow-technical-name">{flow.fullName}</p>
                </div>
                <div className="flow-header-actions">
                  <button 
                    onClick={() => {
                      const salesforceData = generateSalesforceData(flow.fullName);
                      window.open(salesforceData.salesforceUrl, '_blank');
                    }}
                    className="salesforce-view-button"
                    title={`Open this flow in Salesforce (${flow.salesforceId})`}
                  >
                    <ExternalLink size={16} />
                    View in Salesforce
                  </button>
                  <button 
                    onClick={() => setShowXmlModal(true)}
                    className="xml-viewer-button"
                    title="View Flow XML Definition"
                  >
                    <FileText size={16} />
                    View XML
                  </button>
                </div>
              </div>
              
              <div className="flow-header-pills">
                <span className={`flow-pill status ${flow.status.toLowerCase()}`}>
                  {flow.status === 'Active' ? <Play size={14} /> : <Pause size={14} />}
                  {flow.status}
                </span>
                <span className="flow-pill process-type">{flow.processType}</span>
                <span className="flow-pill manageable">{flow.manageableState}</span>
                <span className={`flow-pill impact-score impact-${flow.businessImpactScore >= 8 ? 'high' : flow.businessImpactScore >= 6 ? 'medium' : 'low'}`}>
                  Impact: {flow.businessImpactScore}/10
                </span>
              </div>
            </div>

            {/* Performance Stats */}
            <div className="flow-performance-stats">
              <div className="performance-stat">
                <span className="stat-label">Success Rate</span>
                <span className={`stat-value success-${flow.successRate >= 95 ? 'high' : flow.successRate >= 90 ? 'medium' : 'low'}`}>
                  {flow.successRate}%
                </span>
              </div>
              <div className="performance-stat">
                <span className="stat-label">Frequency</span>
                <span className="stat-value">{flow.executionFrequency}</span>
              </div>
              <div className="performance-stat">
                <span className="stat-label">Avg Time</span>
                <span className="stat-value">{flow.averageExecutionTime}s</span>
              </div>
            </div>

            {/* Main Content Grid */}
            <div className="flow-detail-grid">
              {/* Business Context */}
              <div className="flow-detail-section">
                <h2 className="section-title">Business Context</h2>
                <div className="section-content">
                  <div className="info-block">
                    <h3 className="info-title">Purpose</h3>
                    <p className="info-text">{flow.aiDescription}</p>
                  </div>
                  <div className="info-block">
                    <h3 className="info-title">Business Value</h3>
                    <p className="info-text">{flow.businessPurpose}</p>
                  </div>
                  <div className="info-grid">
                    <div className="info-item">
                      <span className="info-label">Category</span>
                      <span className="info-value">{flow.processCategory}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Trigger</span>
                      <span className="info-value">{flow.triggerType}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Technical Details */}
              <div className="flow-detail-section">
                <h2 className="section-title">Technical Details</h2>
                <div className="section-content">
                  <div className="info-block">
                    <h3 className="info-title">Objects Referenced</h3>
                    <div className="tag-list">
                      {flow.objectsReferenced.map((obj, idx) => (
                        <span key={idx} className="tag object-tag">{obj}</span>
                      ))}
                    </div>
                  </div>
                  <div className="info-block">
                    <h3 className="info-title">Key Fields</h3>
                    <div className="tag-list">
                      {flow.fieldsUsed.map((field, idx) => (
                        <span key={idx} className="tag field-tag">{field}</span>
                      ))}
                    </div>
                  </div>
                  <div className="info-block">
                    <h3 className="info-title">Actions Performed</h3>
                    <div className="tag-list">
                      {flow.actionsPerformed.map((action, idx) => (
                        <span key={idx} className="tag action-tag">{action}</span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Flow Configuration */}
              <div className="flow-detail-section">
                <h2 className="section-title">Flow Configuration</h2>
                <div className="section-content">
                  {flow.flowDescription && (
                    <div className="info-block">
                      <h3 className="info-title">Flow Description</h3>
                      <p className="info-text">{flow.flowDescription}</p>
                    </div>
                  )}
                  <div className="info-grid">
                    <div className="info-item">
                      <span className="info-label">Builder Type</span>
                      <span className="info-value">{flow.builderType || 'Flow Builder'}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Environment</span>
                      <span className="info-value">{flow.environment || 'Default'}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Run As Mode</span>
                      <span className="info-value">{flow.runAsMode || 'System Context'}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Is Template</span>
                      <span className="info-value">{flow.isTemplate ? 'Yes' : 'No'}</span>
                    </div>
                    {flow.triggeringObject && flow.triggeringObject !== 'N/A' && (
                      <div className="info-item">
                        <span className="info-label">Triggering Object</span>
                        <span className="info-value">{flow.triggeringObject}</span>
                      </div>
                    )}
                    {flow.platformEvent && (
                      <div className="info-item">
                        <span className="info-label">Platform Event</span>
                        <span className="info-value">{flow.platformEvent}</span>
                      </div>
                    )}
                    {flow.recordTriggerType && flow.recordTriggerType !== 'N/A' && (
                      <div className="info-item">
                        <span className="info-label">Record Trigger Type</span>
                        <span className="info-value">{flow.recordTriggerType}</span>
                      </div>
                    )}
                    {flow.namespace && (
                      <div className="info-item">
                        <span className="info-label">Namespace</span>
                        <span className="info-value">{flow.namespace}</span>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Dependencies */}
              <div className="flow-detail-section">
                <h2 className="section-title">Dependencies & Impact</h2>
                <div className="section-content">
                  <div className="info-block">
                    <h3 className="info-title">Related Flows</h3>
                    <div className="tag-list">
                      {flow.relatedFlows.map((relatedFlow, idx) => (
                        <span key={idx} className="tag flow-tag">{relatedFlow}</span>
                      ))}
                    </div>
                  </div>
                  <div className="info-block">
                    <h3 className="info-title">Cross-Platform Impact</h3>
                    <ul className="impact-list">
                      {flow.crossPlatformImpact.map((impact, idx) => (
                        <li key={idx} className="impact-item">{impact}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>

              {/* Ownership */}
              <div className="flow-detail-section">
                <h2 className="section-title">Ownership & History</h2>
                <div className="section-content">
                  <div className="info-grid">
                    <div className="info-item">
                      <span className="info-label">Created By</span>
                      <span className="info-value">{flow.createdBy}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Created Date</span>
                      <span className="info-value">{new Date(flow.createdDate).toLocaleDateString()}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Last Modified By</span>
                      <span className="info-value">{flow.lastModifiedBy}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Last Modified</span>
                      <span className="info-value">{new Date(flow.lastModifiedDate).toLocaleDateString()}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Performance Analytics */}
              <div className="flow-detail-section">
                <h2 className="section-title">Performance Analytics</h2>
                <div className="section-content">
                  <div className="info-grid">
                    <div className="info-item">
                      <span className="info-label">Execution Frequency</span>
                      <span className="info-value">{flow.executionFrequency}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Last Execution</span>
                      <span className="info-value">{new Date(flow.lastExecutionDate).toLocaleDateString()}</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Success Rate</span>
                      <span className="info-value">{flow.successRate}%</span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Avg Execution Time</span>
                      <span className="info-value">{flow.averageExecutionTime}s</span>
                    </div>
                  </div>
                  {flow.recentErrors.length > 0 && (
                    <div className="info-block">
                      <h3 className="info-title">Recent Issues</h3>
                      <ul className="error-list">
                        {flow.recentErrors.map((error, idx) => (
                          <li key={idx} className="error-item">{error}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* XML Viewer Modal */}
            {showXmlModal && flow?.xmlContent && (
              <div className="modal-overlay" onClick={() => setShowXmlModal(false)}>
                <div className="xml-modal-content" onClick={(e) => e.stopPropagation()}>
                  <div className="xml-modal-header">
                    <h2 className="xml-modal-title">Flow XML Definition: {flow.displayName}</h2>
                    <button 
                      className="xml-modal-close-btn" 
                      onClick={() => setShowXmlModal(false)}
                      title="Close XML Viewer"
                    >
                      <X size={20} />
                    </button>
                  </div>
                  <div className="xml-modal-body">
                    <pre className="xml-content">
                      <code>{flow.xmlContent}</code>
                    </pre>
                  </div>
                  <div className="xml-modal-footer">
                    <button 
                      onClick={() => navigator.clipboard.writeText(flow.xmlContent || '')}
                      className="copy-xml-button"
                    >
                      <Copy size={16} />
                      Copy XML
                    </button>
                    <span className="xml-info">
                      Flow ID: {flow.salesforceId} | Org: {flow.orgAlias}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    );
  }

  return (
    <div className="main-content-container">
      <div className="main-content-area">
        <div className="page-header">
            <div className="header-left">
                <h1 className="page-title">{itemName} Fields</h1>
                <p className="page-subtitle">
                    {fields.length} field{fields.length !== 1 ? 's' : ''} • {fields.filter(f => f.is_custom).length} custom
                </p>
            </div>
            <div className="header-controls">
                <div className="search-box">
                    <Search size={16} className="search-icon" />
                    <input
                        type="text"
                        placeholder="Search fields..."
                        className="search-input"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                    />
                </div>
                
                <div className="view-toggle">
                    <div className="toggle-buttons">
                        <button
                            onClick={() => setViewMode('grid')}
                            className={`toggle-btn ${viewMode === 'grid' ? 'active' : ''}`}
                            title="Grid View"
                        >
                            <Grid3X3 size={16} />
                        </button>
                        <button
                            onClick={() => setViewMode('list')}
                            className={`toggle-btn ${viewMode === 'list' ? 'active' : ''}`}
                            title="Table View"
                        >
                            <List size={16} />
                        </button>
                    </div>
                </div>
                
                <button
                    className={`filter-toggle-btn ${showNeedsReviewOnly ? 'active' : ''}`}
                    onClick={() => setShowNeedsReviewOnly(!showNeedsReviewOnly)}
                >
                    Needs Review
                </button>
            </div>
        </div>

        <div className="filter-panel">
          <div className="filter-header" onClick={() => setIsFilterVisible(!isFilterVisible)}>
            <h3 className="filter-title">Filters</h3>
            <button className="filter-toggle-button">
              {isFilterVisible ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
            </button>
          </div>
          {isFilterVisible && (
            <div className="filter-body">
              <div className="filter-group">
                <h4 className="filter-group-title">Data Type</h4>
                                <select className="filter-dropdown" value={selectedDataType} onChange={handleDataTypeChange}>
                  <option value="">All Types</option>
                  {availableDataTypes.map(type => (
                    <option key={type} value={type}>{type}</option>
                  ))}
                </select>
              </div>
              
              <div className="filter-group">
                <h4 className="filter-group-title">Confidence Score</h4>
                <select 
                  className="filter-dropdown" 
                  value={confidenceFilter} 
                  onChange={(e) => setConfidenceFilter(e.target.value)}
                >
                  <option value="all">All Scores</option>
                  <option value="high">🟢 High (8-10)</option>
                  <option value="medium">🟡 Medium (6-7.9)</option>
                  <option value="low">🔴 Low (0-5.9)</option>
                </select>
              </div>
            </div>
          )}
        </div>

        {loading && <div className="loading-state">Loading fields...</div>}
        {error && <div className="error-state">{error}</div>}
        {!loading && !error && (
            <>
                {viewMode === 'grid' && (
                    <div className="status-legend">
                        <div className="status-legend-item">
                            <div className="status-legend-color high-confidence"></div>
                            <span>High Confidence (8-10)</span>
                        </div>
                        <div className="status-legend-item">
                            <div className="status-legend-color medium-confidence"></div>
                            <span>Medium Confidence (6-7.9)</span>
                        </div>
                        <div className="status-legend-item">
                            <div className="status-legend-color low-confidence"></div>
                            <span>Low Confidence (0-5.9)</span>
                        </div>

                    </div>
                )}
                
                {viewMode === 'grid' ? (
                    <div className="fields-grid">
                        {data.map(item => (
                            <div 
                                key={item.id} 
                                className={`field-card ${selectedItems.has(item.id) ? 'selected' : ''} ${
                                    item.confidence_score ? (
                                        item.confidence_score >= 8 ? 'high-confidence' : 
                                        item.confidence_score >= 6 ? 'medium-confidence' : 'low-confidence'
                                    ) : ''
                                }`}
                                onClick={() => handleRowClick(item)}
                            >
                                <div className="field-card-header">
                                    <input 
                                        type="checkbox" 
                                        className="field-card-checkbox"
                                        checked={selectedItems.has(item.id)} 
                                        onChange={(e) => {
                                            e.stopPropagation();
                                            handleSelectItem(item.id);
                                        }} 
                                    />
                                    <div className="header-content">
                                        <h3 className="field-card-title">
                                            {item.field_name}
                                            {item.field_label && item.field_label !== item.field_name && (
                                                <span className="field-label">({item.field_label})</span>
                                            )}
                                        </h3>
                                        <div className="header-pills">
                                            <span className={`pill ${item.is_custom ? 'custom' : 'standard'}`}>
                                                {item.is_custom ? 'CUSTOM' : 'STANDARD'}
                                            </span>
                                            <span className="pill data-type">
                                                {item.data_type}
                                            </span>
                                            {item.confidence_score && (
                                                <span className={`pill confidence ${
                                                    item.confidence_score >= 8 ? 'high' : 
                                                    item.confidence_score >= 6 ? 'medium' : 'low'
                                                }`}>
                                                    {item.confidence_score}/10
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                </div>
                                
                                <div className="field-card-body">
                                    <p className={`field-card-description ${
                                        !(item.ai_description || item.description) ? 'empty' : ''
                                    }`}>
                                        {item.ai_description || item.description || 'No description available'}
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="data-table-container">
                        <table className="data-table">
                            <thead>
                            <tr>
                                <th><input type="checkbox" onChange={handleSelectAll} checked={selectedItems.size > 0 && selectedItems.size === data.length} /></th>
                                <th onClick={(e) => requestSort('field_name', e)}>
                                    <div>Field Name {getSortIndicator('field_name')}</div>
                                </th>
                                <th onClick={(e) => requestSort('data_type', e)}>
                                    <div>Data Type {getSortIndicator('data_type')}</div>
                                </th>
                                <th onClick={(e) => requestSort('is_custom', e)}>
                                    <div>Is Custom {getSortIndicator('is_custom')}</div>
                                </th>
                                <th onClick={(e) => requestSort('confidence_score', e)}>
                                    <div>Confidence {getSortIndicator('confidence_score')}</div>
                                </th>
                                <th>
                                    <div>Description</div>
                                </th>
                            </tr>
                            </thead>
                            <tbody>
                            {data.map(item => (
                                <tr key={item.id} 
                                    className={`${selectedItems.has(item.id) ? 'selected' : ''} ${item.needs_review ? 'needs-review' : ''}`}
                                    onClick={() => handleRowClick(item)}>
                                    <td onClick={(e) => e.stopPropagation()}><input type="checkbox" checked={selectedItems.has(item.id)} onChange={() => handleSelectItem(item.id)} /></td>
                                    <td>{item.field_name}</td>
                                    <td>{item.data_type}</td>
                                    <td>{item.is_custom ? 'Yes' : 'No'}</td>
                                    <td>
                                        {item.confidence_score ? (
                                            <span className={`table-confidence-score ${
                                                item.confidence_score >= 8 ? 'high' : 
                                                item.confidence_score >= 6 ? 'medium' : 'low'
                                            }`}>
                                                {item.confidence_score}/10
                                            </span>
                                        ) : (
                                            <span className="no-score">-</span>
                                        )}
                                    </td>
                                    <td>{item.ai_description || item.description || 'No description available'}</td>
                                </tr>
                            ))}
                            </tbody>
                        </table>
                    </div>
                )}

                {analysisStatus && <div className="analysis-status-message">{analysisStatus}</div>}

                {selectedItems.size > 0 && (
                    <div className="contextual-action-bar">
                        <span className="selection-count">{selectedItems.size} item{selectedItems.size > 1 ? 's' : ''} selected</span>
                        <button className="action-button secondary" onClick={() => setShowContextModal(true)} disabled={isAnalyzing}>
                            <BookOpen size={16} />
                            <span>Analyze with Context</span>
                        </button>
                        <button className="action-button" onClick={handleAnalyzeSelected} disabled={isAnalyzing}>
                            <Sparkles size={16} />
                            <span>{isAnalyzing ? 'Analyzing...' : 'Quick Analyze'}</span>
                        </button>
                    </div>
                )}

                <BusinessContextModal
                    isOpen={showContextModal}
                    onClose={() => setShowContextModal(false)}
                    onSubmit={handleContextualAnalysis}
                    selectedFields={Array.from(selectedItems)}
                    objectName={itemName as string}
                />

                {/* Field Detail Modal */}
                {isModalOpen && selectedField && (
                    <div className="modal-overlay" onClick={closeModal}>
                        <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                            <div className="modal-header">
                                <h2 className="modal-title">
                                    {selectedField.field_name}
                                    {selectedField.field_label && selectedField.field_label !== selectedField.field_name && (
                                        <span className="modal-field-label">({selectedField.field_label})</span>
                                    )}
                                </h2>
                                <button className="modal-close-btn" onClick={closeModal}>
                                    <X size={20} />
                                </button>
                            </div>

                            <div className="modal-body">
                                {/* Pills Section */}
                                <div className="modal-pills">
                                    <span className={`modal-pill ${selectedField.is_custom ? 'custom' : 'standard'}`}>
                                        {selectedField.is_custom ? 'CUSTOM' : 'STANDARD'}
                                    </span>
                                    <span className="modal-pill data-type">
                                        {selectedField.data_type}
                                        {selectedField.field_length && ` (${selectedField.field_length})`}
                                        {selectedField.precision_digits && selectedField.scale_digits && ` (${selectedField.precision_digits},${selectedField.scale_digits})`}
                                    </span>
                                    {selectedField.is_required && <span className="modal-pill required">REQUIRED</span>}
                                    {selectedField.is_unique && <span className="modal-pill unique">UNIQUE</span>}
                                    {selectedField.is_formula && <span className="modal-pill formula">FORMULA</span>}
                                    {selectedField.is_encrypted && <span className="modal-pill encrypted">ENCRYPTED</span>}
                                    {selectedField.is_external_id && <span className="modal-pill external-id">EXTERNAL ID</span>}
                                    {selectedField.reference_to && selectedField.reference_to.length > 0 && (
                                        <span className="modal-pill lookup">→ {selectedField.reference_to.join(', ')}</span>
                                    )}
                                    {selectedField.confidence_score && (
                                        <span className={`modal-pill confidence ${
                                            selectedField.confidence_score >= 8 ? 'high' : 
                                            selectedField.confidence_score >= 6 ? 'medium' : 'low'
                                        }`}>
                                            {selectedField.confidence_score}/10
                                        </span>
                                    )}
                                </div>

                                {/* Description Section */}
                                <div className="modal-section">
                                    <h3 className="modal-section-title">Description</h3>
                                    {selectedField.ai_description && (
                                        <div className="modal-description-block ai-description">
                                            <h4 className="modal-description-title">AI Analysis</h4>
                                            <p className="modal-description-text">{selectedField.ai_description}</p>
                                        </div>
                                    )}
                                    {selectedField.description && (
                                        <div className="modal-description-block standard-description">
                                            <h4 className="modal-description-title">Standard Description</h4>
                                            <p className="modal-description-text">{selectedField.description}</p>
                                        </div>
                                    )}
                                    {!selectedField.ai_description && !selectedField.description && (
                                        <p className="modal-no-description">No description available</p>
                                    )}
                                </div>

                                {/* Field Properties */}
                                <div className="modal-section">
                                    <h3 className="modal-section-title">Field Properties</h3>
                                    <div className="modal-properties-grid">
                                        <div className="modal-property-item">
                                            <span className="modal-property-label">Type:</span>
                                            <span className="modal-property-value">{selectedField.data_type}</span>
                                        </div>
                                        {selectedField.field_length && (
                                            <div className="modal-property-item">
                                                <span className="modal-property-label">Length:</span>
                                                <span className="modal-property-value">{selectedField.field_length}</span>
                                            </div>
                                        )}
                                        {selectedField.precision_digits && (
                                            <div className="modal-property-item">
                                                <span className="modal-property-label">Precision:</span>
                                                <span className="modal-property-value">{selectedField.precision_digits}</span>
                                            </div>
                                        )}
                                        {selectedField.scale_digits && (
                                            <div className="modal-property-item">
                                                <span className="modal-property-label">Scale:</span>
                                                <span className="modal-property-value">{selectedField.scale_digits}</span>
                                            </div>
                                        )}
                                        <div className="modal-property-item">
                                            <span className="modal-property-label">Required:</span>
                                            <span className="modal-property-value">{selectedField.is_required ? 'Yes' : 'No'}</span>
                                        </div>
                                        <div className="modal-property-item">
                                            <span className="modal-property-label">Unique:</span>
                                            <span className="modal-property-value">{selectedField.is_unique ? 'Yes' : 'No'}</span>
                                        </div>
                                        <div className="modal-property-item">
                                            <span className="modal-property-label">Custom:</span>
                                            <span className="modal-property-value">{selectedField.is_custom ? 'Yes' : 'No'}</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Additional Information */}
                                {(selectedField.help_text || selectedField.default_value || (selectedField.picklist_values && selectedField.picklist_values.length > 0)) && (
                                    <div className="modal-section">
                                        <h3 className="modal-section-title">Additional Information</h3>
                                        
                                        {selectedField.help_text && (
                                            <div className="modal-info-block">
                                                <h4 className="modal-info-title">Help Text</h4>
                                                <p className="modal-info-content">{selectedField.help_text}</p>
                                            </div>
                                        )}
                                        
                                        {selectedField.default_value && (
                                            <div className="modal-info-block">
                                                <h4 className="modal-info-title">Default Value</h4>
                                                <p className="modal-info-content">{selectedField.default_value}</p>
                                            </div>
                                        )}
                                        
                                        {selectedField.picklist_values && selectedField.picklist_values.length > 0 && (
                                            <div className="modal-info-block">
                                                <h4 className="modal-info-title">Picklist Values</h4>
                                                <div className="modal-picklist-values">
                                                    {Array.isArray(selectedField.picklist_values) 
                                                        ? typeof selectedField.picklist_values[0] === 'string'
                                                            ? (selectedField.picklist_values as string[]).map((value, index) => (
                                                                <span key={index} className="modal-picklist-value">{value}</span>
                                                            ))
                                                            : selectedField.picklist_values.map((pv, index) => (
                                                                <span key={index} className="modal-picklist-value">
                                                                    {typeof pv === 'string' ? pv : (pv.value || pv.label || String(pv))}
                                                                </span>
                                                            ))
                                                        : <span className="modal-picklist-value">{String(selectedField.picklist_values)}</span>
                                                    }
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}
            </>
        )}
      </div>
    </div>
  );
};

export default ObjectFieldsPage; 