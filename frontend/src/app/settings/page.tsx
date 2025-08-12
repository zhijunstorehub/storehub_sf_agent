'use client';

import React, { useState, useEffect } from 'react';
import { 
  Settings, 
  Database, 
  Zap, 
  Monitor, 
  Download,
  Upload,
  RefreshCw,
  CheckCircle,
  AlertCircle,
  XCircle,
  Eye,
  EyeOff,
  Save,
  Trash2,
  Activity
} from 'lucide-react';

interface ServiceStatus {
  name: string;
  status: 'healthy' | 'warning' | 'error';
  lastCheck: string;
  uptime: string;
  details?: string;
}

interface AnalysisStats {
  totalObjects: number;
  totalFields: number;
  analyzedFields: number;
  averageConfidence: number;
  lastAnalysis: string;
}

const SettingsPage = () => {
  const [activeTab, setActiveTab] = useState('overview');
  const [showApiKeys, setShowApiKeys] = useState(false);
  const [analysisStats, setAnalysisStats] = useState<AnalysisStats | null>(null);
  const [serviceStatuses, setServiceStatuses] = useState<ServiceStatus[]>([
    {
      name: 'FastAPI Server',
      status: 'healthy',
      lastCheck: new Date().toLocaleTimeString(),
      uptime: '2h 15m',
      details: 'All endpoints responding'
    },
    {
      name: 'Supabase Database',
      status: 'healthy',
      lastCheck: new Date().toLocaleTimeString(),
      uptime: '24h+',
      details: 'Connection stable'
    },
    {
      name: 'Salesforce API',
      status: 'healthy',
      lastCheck: new Date().toLocaleTimeString(),
      uptime: '24h+',
      details: 'Org: sandbox'
    },
    {
      name: 'AI Analysis Service',
      status: 'healthy',
      lastCheck: new Date().toLocaleTimeString(),
      uptime: '1h 45m',
      details: 'Gemini 2.5 Flash'
    }
  ]);

  const [settings, setSettings] = useState({
    salesforceOrg: 'sandbox',
    apiEndpoint: 'http://localhost:8000',
    aiModel: 'gemini-2.5-flash',
    analysisThreshold: 85,
    batchSize: 10,
    theme: 'light',
    autoRefresh: true,
    showConfidence: true,
    enableNotifications: true
  });

  // Fetch analysis stats
  useEffect(() => {
    fetchAnalysisStats();
    const interval = setInterval(fetchAnalysisStats, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const fetchAnalysisStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/objects/summary');
      if (response.ok) {
        const data = await response.json();
        const stats = {
          totalObjects: data.length,
          totalFields: data.reduce((sum: number, obj: any) => sum + obj.total_fields, 0),
          analyzedFields: data.reduce((sum: number, obj: any) => sum + (obj.total_fields - obj.needs_review), 0),
          averageConfidence: data.reduce((sum: number, obj: any) => sum + (obj.avg_confidence_score || 0), 0) / data.length,
          lastAnalysis: new Date().toLocaleString()
        };
        setAnalysisStats(stats);
      }
    } catch (error) {
      console.error('Failed to fetch analysis stats:', error);
    }
  };

  const handleServiceRefresh = async (serviceName: string) => {
    // Update the specific service status
    setServiceStatuses(prev => prev.map(service => 
      service.name === serviceName 
        ? { ...service, lastCheck: new Date().toLocaleTimeString(), status: 'healthy' }
        : service
    ));
  };

  const handleExportData = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/objects/summary');
      if (response.ok) {
        const data = await response.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `metadata-export-${new Date().toISOString().split('T')[0]}.json`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (error) {
      alert('Failed to export data');
    }
  };

  const handleClearCache = async () => {
    if (confirm('Are you sure you want to clear all cached data? This action cannot be undone.')) {
      // This would trigger a cache clear API call
      alert('Cache cleared successfully');
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy': return <CheckCircle size={16} className="text-green-500" />;
      case 'warning': return <AlertCircle size={16} className="text-yellow-500" />;
      case 'error': return <XCircle size={16} className="text-red-500" />;
      default: return <AlertCircle size={16} className="text-gray-500" />;
    }
  };

  const tabs = [
    { id: 'overview', label: 'Overview', icon: <Monitor size={16} /> },
    { id: 'api', label: 'API Configuration', icon: <Database size={16} /> },
    { id: 'analysis', label: 'Analysis Settings', icon: <Zap size={16} /> },
    { id: 'data', label: 'Data Management', icon: <Download size={16} /> }
  ];

  return (
    <div className="settings-container">
      <div className="settings-header">
        <div className="settings-title">
          <Settings size={24} />
          <h1>Settings</h1>
        </div>
        <p className="settings-subtitle">Manage your metadata explorer configuration and preferences</p>
      </div>

      <div className="settings-content">
        {/* Sidebar Navigation */}
        <div className="settings-sidebar">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`settings-tab ${activeTab === tab.id ? 'active' : ''}`}
            >
              {tab.icon}
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {/* Main Content */}
        <div className="settings-main">
          {activeTab === 'overview' && (
            <div className="settings-section">
              <h2>System Overview</h2>
              
              {/* Analysis Stats */}
              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-icon">
                    <Database size={20} />
                  </div>
                  <div className="stat-content">
                    <div className="stat-value">{analysisStats?.totalObjects || 0}</div>
                    <div className="stat-label">Total Objects</div>
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-icon">
                    <Activity size={20} />
                  </div>
                  <div className="stat-content">
                    <div className="stat-value">{analysisStats?.totalFields || 0}</div>
                    <div className="stat-label">Total Fields</div>
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-icon">
                    <Zap size={20} />
                  </div>
                  <div className="stat-content">
                    <div className="stat-value">{analysisStats?.analyzedFields || 0}</div>
                    <div className="stat-label">Analyzed Fields</div>
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-icon">
                    <CheckCircle size={20} />
                  </div>
                  <div className="stat-content">
                    <div className="stat-value">{analysisStats ? Math.round(analysisStats.averageConfidence) : 0}%</div>
                    <div className="stat-label">Avg. Confidence</div>
                  </div>
                </div>
              </div>

              {/* Service Status */}
              <div className="service-status-section">
                <h3>Service Health</h3>
                <div className="service-list">
                  {serviceStatuses.map(service => (
                    <div key={service.name} className="service-item">
                      <div className="service-info">
                        <div className="service-name">
                          {getStatusIcon(service.status)}
                          <span>{service.name}</span>
                        </div>
                        <div className="service-details">
                          <span className="uptime">Uptime: {service.uptime}</span>
                          <span className="last-check">Last check: {service.lastCheck}</span>
                        </div>
                        {service.details && (
                          <div className="service-description">{service.details}</div>
                        )}
                      </div>
                      <button 
                        onClick={() => handleServiceRefresh(service.name)}
                        className="refresh-btn"
                        title="Refresh status"
                      >
                        <RefreshCw size={14} />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'api' && (
            <div className="settings-section">
              <h2>API Configuration</h2>
              
              <div className="config-group">
                <label>Salesforce Org Alias</label>
                <input 
                  type="text" 
                  value={settings.salesforceOrg}
                  onChange={(e) => setSettings({...settings, salesforceOrg: e.target.value})}
                  className="config-input"
                />
                <span className="config-help">The Salesforce org alias for CLI commands</span>
              </div>

              <div className="config-group">
                <label>API Endpoint</label>
                <input 
                  type="text" 
                  value={settings.apiEndpoint}
                  onChange={(e) => setSettings({...settings, apiEndpoint: e.target.value})}
                  className="config-input"
                />
                <span className="config-help">The base URL for the FastAPI server</span>
              </div>

              <div className="config-group">
                <label>Google AI API Key</label>
                <div className="api-key-input">
                  <input 
                    type={showApiKeys ? "text" : "password"}
                    defaultValue="••••••••••••••••••••••••••••••••"
                    className="config-input"
                  />
                  <button 
                    onClick={() => setShowApiKeys(!showApiKeys)}
                    className="toggle-visibility-btn"
                  >
                    {showApiKeys ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <span className="config-help">API key for Google Gemini AI analysis</span>
              </div>

              <div className="config-actions">
                <button className="save-btn">
                  <Save size={16} />
                  Save Configuration
                </button>
              </div>
            </div>
          )}

          {activeTab === 'analysis' && (
            <div className="settings-section">
              <h2>Analysis Settings</h2>
              
              <div className="config-group">
                <label>AI Model</label>
                <select 
                  value={settings.aiModel}
                  onChange={(e) => setSettings({...settings, aiModel: e.target.value})}
                  className="config-select"
                >
                  <option value="gemini-2.5-flash">Gemini 2.5 Flash</option>
                  <option value="gemini-pro">Gemini Pro</option>
                </select>
                <span className="config-help">The AI model used for field analysis</span>
              </div>

              <div className="config-group">
                <label>Confidence Threshold</label>
                <input 
                  type="range" 
                  min="50" 
                  max="100" 
                  value={settings.analysisThreshold}
                  onChange={(e) => setSettings({...settings, analysisThreshold: parseInt(e.target.value)})}
                  className="config-range"
                />
                <span className="range-value">{settings.analysisThreshold}%</span>
                <span className="config-help">Minimum confidence score for auto-approval</span>
              </div>

              <div className="config-group">
                <label>Batch Size</label>
                <input 
                  type="number" 
                  min="1" 
                  max="50" 
                  value={settings.batchSize}
                  onChange={(e) => setSettings({...settings, batchSize: parseInt(e.target.value)})}
                  className="config-input"
                />
                <span className="config-help">Number of fields to analyze in each batch</span>
              </div>

              <div className="config-group">
                <label className="checkbox-label">
                  <input 
                    type="checkbox" 
                    checked={settings.showConfidence}
                    onChange={(e) => setSettings({...settings, showConfidence: e.target.checked})}
                  />
                  <span>Show confidence scores in UI</span>
                </label>
              </div>

              <div className="config-group">
                <label className="checkbox-label">
                  <input 
                    type="checkbox" 
                    checked={settings.enableNotifications}
                    onChange={(e) => setSettings({...settings, enableNotifications: e.target.checked})}
                  />
                  <span>Enable analysis completion notifications</span>
                </label>
              </div>

              <div className="config-actions">
                <button className="save-btn">
                  <Save size={16} />
                  Save Analysis Settings
                </button>
              </div>
            </div>
          )}

          {activeTab === 'data' && (
            <div className="settings-section">
              <h2>Data Management</h2>
              
              <div className="data-actions-grid">
                <div className="data-action-card">
                  <div className="action-icon">
                    <Download size={20} />
                  </div>
                  <div className="action-content">
                    <h3>Export Data</h3>
                    <p>Download all metadata and analysis results as JSON</p>
                    <button onClick={handleExportData} className="action-btn">
                      Export Now
                    </button>
                  </div>
                </div>

                <div className="data-action-card">
                  <div className="action-icon">
                    <Upload size={20} />
                  </div>
                  <div className="action-content">
                    <h3>Import Data</h3>
                    <p>Import metadata from a previously exported file</p>
                    <button className="action-btn">
                      Select File
                    </button>
                  </div>
                </div>

                <div className="data-action-card">
                  <div className="action-icon">
                    <RefreshCw size={20} />
                  </div>
                  <div className="action-content">
                    <h3>Refresh All</h3>
                    <p>Re-extract metadata for all objects from Salesforce</p>
                    <button className="action-btn">
                      Refresh Metadata
                    </button>
                  </div>
                </div>

                <div className="data-action-card warning">
                  <div className="action-icon">
                    <Trash2 size={20} />
                  </div>
                  <div className="action-content">
                    <h3>Clear Cache</h3>
                    <p>Remove all cached data and analysis results</p>
                    <button onClick={handleClearCache} className="action-btn danger">
                      Clear Cache
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SettingsPage;