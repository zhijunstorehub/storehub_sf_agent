'use client';

import React, { useState, useMemo, useEffect, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Search, ChevronDown, Sparkles, Download } from 'lucide-react';

type DataObject = {
  id: string;
  name: string;
  fields: number;
  custom_fields: number;
  last_analyzed: string;
  needs_review?: boolean;
};

type FlowMetadata = {
  id: string;
  name: string;
  label: string;
  type: string;
  status: string;
  process_type: string;
  description: string;
  last_modified: string;
  last_modified_by: string;
  trigger_type: string;
  triggering_object: string;
  triggering_object_id: string;
  record_trigger_type: string;
  manageable_state: string;
  namespace_prefix: string | null;
  is_template: boolean;
  builder: string;
  api_version: number;
  active_version_id: string | null;
  flow_definition_id: string;
};

// Column definitions for the flows table
type FlowColumn = {
  key: keyof FlowMetadata;
  label: string;
  width: number;
  sortable: boolean;
  visible: boolean;
  formatter?: (value: any) => string;
};

const DEFAULT_FLOW_COLUMNS: FlowColumn[] = [
  { key: 'name', label: 'API Name', width: 250, sortable: true, visible: true },
  { key: 'label', label: 'Display Name', width: 300, sortable: true, visible: true },
  { key: 'status', label: 'Status', width: 100, sortable: true, visible: true },
  { key: 'type', label: 'Type', width: 80, sortable: true, visible: false },
  { key: 'process_type', label: 'Process Type', width: 150, sortable: true, visible: true },
  { key: 'description', label: 'Description', width: 300, sortable: true, visible: true },
  { key: 'triggering_object', label: 'Triggering Object', width: 180, sortable: true, visible: true },
  { key: 'trigger_type', label: 'Trigger Type', width: 150, sortable: true, visible: true },
  { key: 'record_trigger_type', label: 'Record Trigger', width: 130, sortable: true, visible: false },
  { key: 'last_modified', label: 'Last Modified', width: 140, sortable: true, visible: true, 
    formatter: (value) => value ? new Date(value).toLocaleDateString() : 'N/A' },
  { key: 'last_modified_by', label: 'Modified By', width: 150, sortable: true, visible: false },
  { key: 'builder', label: 'Builder', width: 120, sortable: true, visible: false },
  { key: 'manageable_state', label: 'Manageable', width: 100, sortable: true, visible: false },
  { key: 'api_version', label: 'API Version', width: 100, sortable: true, visible: false },
  { key: 'is_template', label: 'Template', width: 80, sortable: true, visible: false,
    formatter: (value) => value ? 'Yes' : 'No' },
  { key: 'namespace_prefix', label: 'Namespace', width: 120, sortable: true, visible: false,
    formatter: (value) => value || 'None' },
  { key: 'active_version_id', label: 'Active Version', width: 150, sortable: true, visible: false,
    formatter: (value) => value || 'None' },
  { key: 'triggering_object_id', label: 'Triggering ID', width: 150, sortable: true, visible: false },
  { key: 'flow_definition_id', label: 'Definition ID', width: 200, sortable: true, visible: false },
];

type SortConfig = {
  key: keyof DataObject;
  direction: 'asc' | 'desc';
};

// Mock Data for flows (kept as fallback)
const mockFlowsData: DataObject[] = [
  { id: '5', name: 'New Lead Flow', fields: 0, custom_fields: 0, last_analyzed: '2024-07-29' },
  { id: '6', name: 'Opportunity Close Flow', fields: 0, custom_fields: 0, last_analyzed: '2024-07-28' },
];

const DataTablePage = () => {
  const [showNeedsReviewOnly, setShowNeedsReviewOnly] = useState(false);
  const router = useRouter();
  const params = useParams();
  const metadataType = params.metadataType as string;
  const [selectedItems, setSelectedItems] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState('');
  const [sortConfig, setSortConfig] = useState<SortConfig[]>([
    { key: 'name', direction: 'asc' }
  ]);
  const [columnWidths, setColumnWidths] = useState({
    name: 250,
    fields: 150,
    custom_fields: 150,
    last_analyzed: 200,
    // Flow-specific columns
    type: 120,
    status: 100,
    description: 300,
    triggering_object: 180,
    last_modified: 140,
  });
  const [objectsData, setObjectsData] = useState<DataObject[]>([]);
  const [flowsData, setFlowsData] = useState<FlowMetadata[]>([]);
  
  // Column visibility state for flows table
  const [flowColumns, setFlowColumns] = useState<FlowColumn[]>(DEFAULT_FLOW_COLUMNS);
  const [showColumnSelector, setShowColumnSelector] = useState(false);
  const [loading, setLoading] = useState(true);
  const [isExtracting, setIsExtracting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Simple in-memory cache for flows data
  const CACHE_TTL = 5 * 60 * 1000; // 5 minutes
  const flowsCacheRef = useRef<{data: any, timestamp: number} | null>(null);

  // Fetch real flow data from database
  const fetchFlowsData = async (forceRefresh: boolean = false) => {
    try {
      setLoading(true);
      console.log('🔄 Fetching flows data from database...');
      const response = await fetch(`http://localhost:8000/api/flows?_t=${Date.now()}`);
      
      console.log('📡 Response status:', response.status, response.statusText);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: Failed to fetch flows from database`);
      }
      
      const flows = await response.json();
      console.log('📦 Retrieved flows from database:', flows.length);
      
      if (Array.isArray(flows)) {
        // Transform database flows to match expected format
        console.log('✅ Using database flow data');
        const transformedFlows: FlowMetadata[] = flows.map((flowData: any, index: number) => ({
          id: String(flowData.id || index + 1),
          name: flowData.name,
          label: flowData.label || flowData.name,
          type: flowData.type || 'Flow',
          status: flowData.status,
          process_type: flowData.process_type || 'Unknown',
          description: flowData.description || 'No description available',
          last_modified: flowData.last_modified || new Date().toISOString(),
          last_modified_by: flowData.last_modified_by || 'Unknown',
          trigger_type: flowData.trigger_type || 'Unknown',
          triggering_object: flowData.triggering_object || 'None',
          triggering_object_id: flowData.triggering_object_id || '',
          record_trigger_type: flowData.record_trigger_type || 'Unknown',
          manageable_state: flowData.manageable_state || 'unmanaged',
          namespace_prefix: flowData.namespace_prefix,
          is_template: flowData.is_template || false,
          builder: flowData.builder || 'Unknown',
          api_version: flowData.api_version || 0,
          active_version_id: flowData.active_version_id,
          flow_definition_id: flowData.flow_definition_id || '',
          run_in_mode: flowData.run_in_mode || 'Unknown',
          start_element_reference: flowData.start_element_reference || 'Unknown',
          last_run_date: flowData.last_run_date || 'Never',
          created_by: flowData.created_by || 'Unknown',
          created_date: flowData.created_date || 'Unknown',
          builder_type: flowData.builder_type || 'Cloud Flow Designer',
          active_version_number: flowData.active_version_number || 'Unknown',
          is_active: flowData.is_active || false,
          environment: flowData.environment || 'Sandbox',
          source_template: flowData.source_template || 'None',
          processMetadataValues: flowData.processMetadataValues || [],
          interview_label: flowData.interview_label || 'No interview label',
          environments: flowData.environments || ['Sandbox']
        }));
             
        setFlowsData(transformedFlows);
        console.log('✅ Database flows data set:', transformedFlows.length, 'flows');
        console.log('🔍 First 3 flows triggering objects:', transformedFlows.slice(0, 3).map(f => ({ name: f.name, triggering_object: f.triggering_object })));

        // Data successfully loaded from database
      } else {
        console.log('❌ No flows found in database response');
        setError('No flow data found in database');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
      setFlowsData([]);
    } finally {
      setLoading(false);
    }
  };

  // Fetch real objects data
  const fetchObjectsData = async () => {
    if (metadataType === 'flows') {
      await fetchFlowsData();
      return;
    }
    
    if (metadataType !== 'objects') {
      setObjectsData(mockFlowsData);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      const response = await fetch('http://localhost:8000/api/objects/summary');
      if (!response.ok) {
        throw new Error('Failed to fetch objects summary');
      }
      
      const apiData = await response.json();
      
      // Transform API data to match our DataObject type
      const transformedData: DataObject[] = apiData.map((obj: any, index: number) => ({
        id: String(index + 1),
        name: obj.object_name,
        fields: obj.total_fields,
        custom_fields: obj.custom_fields,
        last_analyzed: new Date().toISOString().split('T')[0], // Current date as placeholder
        needs_review: obj.needs_review > 0
      }));
      
      setObjectsData(transformedData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
      // Fallback to empty array on error
      setObjectsData([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    console.log('🔄 useEffect triggered, metadataType:', metadataType);
    fetchObjectsData();
  }, [metadataType]);

  // Extract metadata for objects with 0 fields
  const handleExtractFields = async () => {
    if (metadataType !== 'objects') return;
    
    setIsExtracting(true);
    try {
      // Find objects that need field extraction (have 0 fields)
      const objectsNeedingExtraction = objectsData
        .filter(obj => obj.fields === 0)
        .map(obj => obj.name);
      
      if (objectsNeedingExtraction.length === 0) {
        alert('All objects already have field metadata!');
        return;
      }

      const response = await fetch('http://localhost:8000/api/salesforce/retrieve', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          object_names: objectsNeedingExtraction
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to trigger field extraction');
      }

      const result = await response.json();
      alert(`✅ ${result.message}\n\nThe extraction is running in the background. Refresh the page in a few minutes to see the updated field counts.`);
      
      // Optionally refresh the data after a delay
      setTimeout(() => {
        fetchObjectsData();
      }, 30000); // Refresh after 30 seconds
      
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An unknown error occurred';
      alert(`❌ Error: ${errorMessage}`);
    } finally {
      setIsExtracting(false);
    }
  };

  const data = useMemo(() => {
    // Use appropriate data based on metadata type
    const tableData = metadataType === 'flows' ? 
      flowsData.map(flow => ({
        id: flow.id,
        name: flow.name,
        fields: 0, // Flows don't have fields in the same way
        custom_fields: 0,
        last_analyzed: flow.last_modified || new Date().toISOString().split('T')[0],
        needs_review: false,
        // Flow-specific data
        type: flow.type,
        status: flow.status,
        description: flow.description,
        trigger_type: flow.trigger_type
      })) : [...objectsData];

    console.log('🔍 Data calculation:', {
      metadataType,
      flowsDataLength: flowsData.length,
      objectsDataLength: objectsData.length,
      tableDataLength: tableData.length
    });

    const filteredData = tableData.filter(item => {
      const searchMatch = item.name.toLowerCase().includes(searchQuery.toLowerCase());
      const reviewMatch = !showNeedsReviewOnly || item.needs_review;
      return searchMatch && reviewMatch;
    });

    if (sortConfig.length > 0) {
      filteredData.sort((a, b) => {
        for (const sort of sortConfig) {
          const { key, direction } = sort;
          const aValue = a[key];
          const bValue = b[key];

          if (aValue === undefined || aValue === null || bValue === undefined || bValue === null) {
            return 0;
          }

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
  }, [objectsData, flowsData, metadataType, searchQuery, sortConfig, showNeedsReviewOnly]);

  // Debug log the data being rendered
  useEffect(() => {
    if (metadataType === 'flows' && data.length > 0) {
      console.log('🎯 Table rendering data sample:', data.slice(0, 2).map(item => ({
        name: item.name,
        triggering_object: (item as any).triggering_object,
        type: typeof (item as any).triggering_object
      })));
    }
  }, [data, metadataType]);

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

  const handleRowClick = (itemName: string) => () => {
    router.push(`/platform/${params.platformName}/${metadataType}/${itemName}`);
  };

  const requestSort = (key: keyof DataObject) => {
    setSortConfig(prevConfig => {
      const newConfig = [...prevConfig];
      const existingSortIndex = newConfig.findIndex(sort => sort.key === key);

      if (existingSortIndex !== -1) {
        const existingSort = newConfig[existingSortIndex];
        if (existingSort.direction === 'asc') {
          existingSort.direction = 'desc';
        } else {
          // If descending, remove it from the sort
          newConfig.splice(existingSortIndex, 1);
        }
      } else {
        // If not sorted, add it as ascending
        newConfig.push({ key, direction: 'asc' });
      }
      return newConfig;
    });
  };

  const getSortIndicator = (key: keyof DataObject) => {
    const sort = sortConfig.find(s => s.key === key);
    if (!sort) return null;
    return sort.direction === 'asc' ? '▲' : '▼';
  };

  const startResizing = (
    e: React.MouseEvent<HTMLDivElement>,
    column: keyof typeof columnWidths
  ) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = columnWidths[column];

    const handleMouseMove = (e: MouseEvent) => {
      const newWidth = startWidth + (e.clientX - startX);
      if (newWidth > 100) { // Minimum width
        setColumnWidths(prev => ({ ...prev, [column]: newWidth }));
      }
    };

    const handleMouseUp = () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  };

  return (
    <div className="page-container">
      <div className="table-header">
        <div className="page-title-section">
          <h1 className="page-title">{String(metadataType).charAt(0).toUpperCase() + String(metadataType).slice(1)}</h1>
          <div className="metadata-context">
            <span className="metadata-count">{data.length} {metadataType}</span>
          </div>
        </div>
        <div className="table-controls">
          <div className="search-box">
            <Search size={16} className="search-icon" />
            <input 
              type="text" 
              placeholder="Search..." 
              className="search-input" 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <div className="table-control-buttons">
            {metadataType === 'flows' && (
              <div className="column-selector-wrapper">
                <button 
                  className="column-selector-btn"
                  onClick={() => setShowColumnSelector(!showColumnSelector)}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <rect x="3" y="4" width="18" height="2"/>
                    <rect x="3" y="11" width="18" height="2"/>
                    <rect x="3" y="18" width="18" height="2"/>
                  </svg>
                  Columns
                </button>
                {showColumnSelector && (
                  <div className="column-selector-dropdown">
                    <div className="column-selector-header">
                      <h4>Show/Hide Columns</h4>
                      <button onClick={() => setShowColumnSelector(false)}>
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <line x1="18" y1="6" x2="6" y2="18"></line>
                          <line x1="6" y1="6" x2="18" y2="18"></line>
                        </svg>
                      </button>
                    </div>
                    <div className="column-selector-list">
                      {flowColumns.map((column, index) => (
                        <label key={column.key} className="column-selector-item">
                          <input
                            type="checkbox"
                            checked={column.visible}
                            onChange={(e) => {
                              const newColumns = [...flowColumns];
                              newColumns[index].visible = e.target.checked;
                              setFlowColumns(newColumns);
                            }}
                          />
                          <span>{column.label}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
            <button 
              onClick={() => setShowNeedsReviewOnly(!showNeedsReviewOnly)}
              className={`filter-toggle-btn ${showNeedsReviewOnly ? 'active' : ''}`}
            >
              Needs Review
            </button>
          </div>
          {metadataType === 'objects' && (
            <button 
              onClick={handleExtractFields}
              disabled={isExtracting}
              className={`extract-fields-btn ${isExtracting ? 'extracting' : ''}`}
              title="Extract field metadata for objects with 0 fields"
            >
              <Download size={16} />
              {isExtracting ? 'Extracting...' : 'Extract Fields'}
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="loading-state">
          <p>Loading {metadataType}...</p>
        </div>
      ) : error ? (
        <div className="error-state">
          <p>Error: {error}</p>
          <button onClick={fetchObjectsData} className="retry-button">Retry</button>
        </div>
      ) : metadataType === 'flows' ? (
        // New comprehensive flows table
        <div className="flows-table-wrapper">

          {/* Responsive Table Container */}
          <div className="flows-table-container">
            <table className="flows-table">
              <thead>
                <tr>
                  <th className="checkbox-column">
                    <input type="checkbox" onChange={handleSelectAll} />
                  </th>
                  {flowColumns.filter(col => col.visible).map(column => (
                    <th 
                      key={column.key}
                      style={{ minWidth: column.width }}
                      className={column.sortable ? 'sortable' : ''}
                      onClick={column.sortable ? () => requestSort(column.key as keyof DataObject) : undefined}
                    >
                      <div className="header-content">
                        <span>{column.label}</span>
                        {column.sortable && <span className="sort-indicator">{getSortIndicator(column.key as keyof DataObject)}</span>}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {flowsData.length === 0 ? (
                  <tr>
                    <td colSpan={flowColumns.filter(col => col.visible).length + 1} className="empty-state">
                      No flows found
                    </td>
                  </tr>
                ) : (
                  flowsData.map(flow => (
                    <tr 
                      key={flow.id}
                      className={`flow-row ${selectedItems.has(flow.id) ? 'selected' : ''}`}
                      onClick={handleRowClick(flow.name)}
                    >
                      <td className="checkbox-column">
                        <input 
                          type="checkbox" 
                          checked={selectedItems.has(flow.id)} 
                          onClick={(e) => e.stopPropagation()} 
                          onChange={() => handleSelectItem(flow.id)} 
                        />
                      </td>
                      {flowColumns.filter(col => col.visible).map(column => (
                        <td key={column.key} className={`column-${column.key}`}>
                          {column.key === 'status' ? (
                            <span className={`status-badge ${flow.status === 'Active' ? 'status-active' : 'status-inactive'}`}>
                              {flow.status}
                            </span>
                          ) : column.formatter ? (
                            column.formatter(flow[column.key])
                          ) : (
                            String(flow[column.key] || 'N/A')
                          )}
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        // Original objects table
        <div className="data-table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: 50 }}><input type="checkbox" onChange={handleSelectAll} /></th>
                <th style={{ width: columnWidths.name }} onClick={() => requestSort('name')}>
                  <div>Name {getSortIndicator('name')}</div>
                  <div className="resize-handle" onMouseDown={(e) => startResizing(e, 'name')} />
                </th>
                <th style={{ width: columnWidths.fields }} onClick={() => requestSort('fields')}>
                  <div>Fields {getSortIndicator('fields')}</div>
                  <div className="resize-handle" onMouseDown={(e) => startResizing(e, 'fields')} />
                </th>
                <th style={{ width: columnWidths.custom_fields }} onClick={() => requestSort('custom_fields')}>
                  <div>Custom Fields {getSortIndicator('custom_fields')}</div>
                  <div className="resize-handle" onMouseDown={(e) => startResizing(e, 'custom_fields')} />
                </th>
                <th style={{ width: columnWidths.last_analyzed }} onClick={() => requestSort('last_analyzed')}>
                  <div>Last Analyzed {getSortIndicator('last_analyzed')}</div>
                  <div className="resize-handle" onMouseDown={(e) => startResizing(e, 'last_analyzed')} />
                </th>
              </tr>
            </thead>
            <tbody>
              {data.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', padding: '40px' }}>
                    No {metadataType} found
                  </td>
                </tr>
              ) : (
                data.map(item => (
                  <tr 
                    key={item.id} 
                    className={`${selectedItems.has(item.id) ? 'selected' : ''} ${item.needs_review ? 'needs-review' : ''}`}
                    onClick={handleRowClick(item.name)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td><input 
                      type="checkbox" 
                      checked={selectedItems.has(item.id)} 
                      onClick={(e) => e.stopPropagation()} 
                      onChange={() => handleSelectItem(item.id)} 
                    /></td>
                    <td>{item.name}</td>
                    <td>{item.fields}</td>
                    <td>{item.custom_fields}</td>
                    <td>{item.last_analyzed}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {selectedItems.size > 0 && (
        <div className="contextual-action-bar">
          <span className="selection-count">{selectedItems.size} item{selectedItems.size > 1 ? 's' : ''} selected</span>
          <button className="action-button">
            <Sparkles size={16} />
            <span>Analyze Selected</span>
          </button>
        </div>
      )}
    </div>
  );
};

export default DataTablePage; 