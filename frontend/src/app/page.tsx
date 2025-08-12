'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { 
  ArrowRight, Database, GitBranch, Share2, Activity, TrendingUp, 
  Users, Target, Clock, CheckCircle, AlertCircle, Zap, BarChart3,
  FileText, Settings, Search, Play
} from 'lucide-react';

const HomePage = () => {
  const router = useRouter();
  const [stats, setStats] = useState({
    totalFields: 519, // Account: 235 + Contact: 142 + Opportunity: 142
    analyzedFields: 377, // Fields with AI descriptions
    platforms: 4,
    confidence: 79.5
  });

  const [recentActivity] = useState([
    {
      id: 1,
      type: 'analysis',
      title: 'Contact fields analyzed',
      description: '142 fields processed with 77.5% high confidence',
      time: '2 hours ago',
      icon: <CheckCircle size={16} />,
      status: 'completed'
    },
    {
      id: 2,
      type: 'analysis',
      title: 'Account fields analyzed',
      description: '235 fields processed with 82.1% high confidence',
      time: '4 hours ago',
      icon: <CheckCircle size={16} />,
      status: 'completed'
    },
    {
      id: 3,
      type: 'analysis',
      title: 'Opportunity field analysis',
      description: 'AI analysis completed for all opportunity fields',
      time: '1 day ago',
      icon: <CheckCircle size={16} />,
      status: 'completed'
    }
  ]);

  const [quickActions] = useState([
    {
      title: 'Analyze New Fields',
      description: 'Run AI analysis on unprocessed fields',
      icon: <Zap size={20} />,
      action: () => router.push('/platform/salesforce/objects'),
      color: 'blue'
    },
    {
      title: 'View Analysis Status',
      description: 'Check progress of running analysis jobs',
      icon: <Activity size={20} />,
      action: () => router.push('/analysis-status'),
      color: 'green'
    },
    {
      title: 'Explore Platforms',
      description: 'Browse all connected data platforms',
      icon: <Database size={20} />,
      action: () => router.push('/platform'),
      color: 'purple'
    },
    {
      title: 'Field Explorer',
      description: 'Search and explore field definitions',
      icon: <Search size={20} />,
      action: () => router.push('/platform/salesforce/objects'),
      color: 'orange'
    }
  ]);

  const [platformOverview] = useState([
    {
      name: 'Salesforce',
      status: 'active',
      objects: 3,
      fields: 519,
      analyzed: 377,
      completion: 72.6,
      lastSync: '2 hours ago'
    },
    {
      name: 'Chargebee',
      status: 'ready',
      objects: 4,
      fields: 0,
      analyzed: 0,
      completion: 0,
      lastSync: 'Not synced'
    },
    {
      name: 'Redshift',
      status: 'coming-soon',
      objects: 0,
      fields: 0,
      analyzed: 0,
      completion: 0,
      lastSync: 'Not available'
    },
    {
      name: 'AWS',
      status: 'coming-soon',
      objects: 0,
      fields: 0,
      analyzed: 0,
      completion: 0,
      lastSync: 'Not available'
    }
  ]);

  return (
    <div className="dashboard-container">
      {/* Welcome Section */}
      <div className="dashboard-welcome">
        <div className="welcome-content">
          <h1 className="dashboard-title">Welcome to Metadata Explorer</h1>
          <p className="dashboard-subtitle">
            Get insights into your data landscape with AI-powered field analysis and comprehensive metadata exploration.
          </p>
        </div>
        <div className="welcome-stats">
          <div className="welcome-stat">
            <span className="stat-value">{stats.totalFields}</span>
            <span className="stat-label">Total Fields</span>
          </div>
          <div className="welcome-stat">
            <span className="stat-value">{stats.analyzedFields}</span>
            <span className="stat-label">Analyzed</span>
          </div>
          <div className="welcome-stat">
            <span className="stat-value">{stats.confidence}%</span>
            <span className="stat-label">Avg. Confidence</span>
          </div>
        </div>
      </div>

      {/* Main Dashboard Grid */}
      <div className="dashboard-grid">
        {/* Analytics Overview */}
        <div className="dashboard-card analytics-card">
          <div className="card-header">
            <h3 className="card-title">
              <BarChart3 size={20} />
              Analytics Overview
            </h3>
          </div>
          <div className="analytics-content">
            <div className="metric-row">
              <div className="metric">
                <span className="metric-label">Field Coverage</span>
                <div className="metric-bar">
                  <div className="metric-fill" style={{ width: `${(stats.analyzedFields / stats.totalFields) * 100}%` }}></div>
                </div>
                <span className="metric-value">{Math.round((stats.analyzedFields / stats.totalFields) * 100)}%</span>
              </div>
            </div>
            <div className="analytics-grid">
              <div className="analytics-item">
                <TrendingUp size={16} className="analytics-icon positive" />
                <span className="analytics-text">High confidence rate</span>
              </div>
              <div className="analytics-item">
                <Target size={16} className="analytics-icon neutral" />
                <span className="analytics-text">Ready for production</span>
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="dashboard-card actions-card">
          <div className="card-header">
            <h3 className="card-title">
              <Zap size={20} />
              Quick Actions
            </h3>
          </div>
          <div className="actions-grid">
            {quickActions.map((action, index) => (
              <button
                key={index}
                className={`action-button action-button--${action.color}`}
                onClick={action.action}
              >
                <div className="action-icon">
                  {action.icon}
                </div>
                <div className="action-content">
                  <span className="action-title">{action.title}</span>
                  <span className="action-description">{action.description}</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Platform Status */}
        <div className="dashboard-card platforms-card">
          <div className="card-header">
            <h3 className="card-title">
              <Database size={20} />
              Platform Status
            </h3>
            <button className="view-all-btn" onClick={() => router.push('/platform')}>
              View All
            </button>
          </div>
          <div className="platforms-list">
            {platformOverview.map((platform, index) => (
              <div key={index} className="platform-item">
                <div className="platform-info">
                  <span className="platform-name">{platform.name}</span>
                  <span className={`platform-status platform-status--${platform.status}`}>
                    {platform.status === 'active' && 'Active'}
                    {platform.status === 'ready' && 'Ready'}
                    {platform.status === 'coming-soon' && 'Coming Soon'}
                  </span>
                </div>
                <div className="platform-metrics">
                  <span className="platform-metric">{platform.fields} fields</span>
                  {platform.status === 'active' && (
                    <span className="platform-completion">{platform.completion}% analyzed</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="dashboard-card activity-card">
          <div className="card-header">
            <h3 className="card-title">
              <Clock size={20} />
              Recent Activity
            </h3>
            <button className="view-all-btn" onClick={() => router.push('/analysis-status')}>
              View All
            </button>
          </div>
          <div className="activity-list">
            {recentActivity.map((activity) => (
              <div key={activity.id} className="activity-item">
                <div className="activity-icon">
                  {activity.icon}
                </div>
                <div className="activity-content">
                  <span className="activity-title">{activity.title}</span>
                  <span className="activity-description">{activity.description}</span>
                  <span className="activity-time">{activity.time}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>


    </div>
  );
};

export default HomePage; 