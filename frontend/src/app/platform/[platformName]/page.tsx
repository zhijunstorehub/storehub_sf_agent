'use client';

import React from 'react';
import { useRouter, useParams } from 'next/navigation';
import { Database, Workflow, Box, ArrowRight, BarChart3, Settings, Users, FileText, Activity, Shield } from 'lucide-react';

const metadataTypes = {
  salesforce: [
    // Core Business Logic (Priority 1)
    { 
      name: 'Objects', 
      icon: <Database size={24} />, 
      description: 'Explore 11 objects including Account, Contact, Lead, Opportunity with comprehensive field analysis.',
      features: ['Custom Objects', 'Standard Objects', 'Field Analysis', 'Relationships'],
      color: 'blue',
      status: 'ready',
      category: 'Core Business',
      priority: 1
    },
    { 
      name: 'RecordTypes', 
      icon: <Box size={24} />, 
      description: 'Analyze record types that define business process variations and data entry forms.',
      features: ['Business Processes', 'Picklist Values', 'Page Layouts', 'Field Visibility'],
      color: 'blue',
      status: 'ready',
      category: 'Core Business',
      priority: 1
    },
    
    // Business Automation (Priority 1)
    { 
      name: 'Flows', 
      icon: <Workflow size={24} />, 
      description: 'Analyze 445 automation workflows including screen flows, record-triggered flows, and scheduled processes.',
      features: ['Screen Flows', 'Record-Triggered', 'Platform Events', 'Scheduled'],
      color: 'purple',
      status: 'ready',
      category: 'Automation',
      priority: 1
    },
    { 
      name: 'ValidationRules', 
      icon: <Shield size={24} />, 
      description: 'Examine data quality rules and business constraints that ensure data integrity.',
      features: ['Field Validation', 'Business Rules', 'Error Messages', 'Conditional Logic'],
      color: 'purple',
      status: 'ready',
      category: 'Automation',
      priority: 1
    },
    { 
      name: 'ApexClasses', 
      icon: <FileText size={24} />, 
      description: 'Explore 2,298+ custom business logic components including web services, batch jobs, and integrations.',
      features: ['Business Logic', 'Integrations', 'Web Services', 'Batch Processing'],
      color: 'purple',
      status: 'ready',
      category: 'Automation',
      priority: 1
    },
    { 
      name: 'ApexTriggers', 
      icon: <Activity size={24} />, 
      description: 'Analyze 37+ data automation triggers that execute before and after record operations.',
      features: ['Before/After Logic', 'Data Modification', 'Business Rules', 'Bulk Operations'],
      color: 'purple',
      status: 'ready',
      category: 'Automation',
      priority: 1
    },
    
    // User Experience (Priority 1-2)
    { 
      name: 'Layouts', 
      icon: <Settings size={24} />, 
      description: 'Examine page layouts that define field visibility and user experience.',
      features: ['Field Arrangement', 'Sections', 'Related Lists', 'Quick Actions'],
      color: 'green',
      status: 'ready',
      category: 'User Experience',
      priority: 1
    },
    { 
      name: 'ListViews', 
      icon: <BarChart3 size={24} />, 
      description: 'Analyze list views and data access patterns for different user groups.',
      features: ['Filters', 'Columns', 'Sharing', 'Mass Actions'],
      color: 'green',
      status: 'ready',
      category: 'User Experience',
      priority: 2
    },
    { 
      name: 'CustomApplications', 
      icon: <Box size={24} />, 
      description: 'Explore custom apps that organize business functionality and navigation.',
      features: ['App Menu', 'Tabs', 'Utility Bar', 'Navigation'],
      color: 'green',
      status: 'ready',
      category: 'User Experience',
      priority: 2
    },
    
    // Security & Access Control (Priority 1-2)
    { 
      name: 'Profiles', 
      icon: <Users size={24} />, 
      description: 'Analyze user profiles that define system-wide permissions and access levels.',
      features: ['Object Permissions', 'Field Security', 'Tab Visibility', 'IP Restrictions'],
      color: 'red',
      status: 'ready',
      category: 'Security',
      priority: 1
    },
    { 
      name: 'PermissionSets', 
      icon: <Shield size={24} />, 
      description: 'Examine granular permission sets that extend user capabilities.',
      features: ['Custom Permissions', 'Object Access', 'Field Permissions', 'Apex Classes'],
      color: 'red',
      status: 'ready',
      category: 'Security',
      priority: 1
    },
    { 
      name: 'SharingRules', 
      icon: <Users size={24} />, 
      description: 'Explore data sharing rules that control record-level access.',
      features: ['Owner Rules', 'Criteria Rules', 'Public Groups', 'Territory Rules'],
      color: 'red',
      status: 'ready',
      category: 'Security',
      priority: 2
    },
    
    // Analytics & Reporting (Priority 2)
    { 
      name: 'Reports', 
      icon: <BarChart3 size={24} />, 
      description: 'Analyze business intelligence reports and data visualization structures.',
      features: ['Report Types', 'Filters', 'Grouping', 'Charts'],
      color: 'yellow',
      status: 'ready',
      category: 'Analytics',
      priority: 2
    },
    { 
      name: 'Dashboards', 
      icon: <BarChart3 size={24} />, 
      description: 'Examine executive dashboards and real-time business metrics.',
      features: ['Dashboard Components', 'Running User', 'Filters', 'Subscriptions'],
      color: 'yellow',
      status: 'ready',
      category: 'Analytics',
      priority: 2
    },
    
    // Integration & External Systems (Priority 3)
    { 
      name: 'ConnectedApps', 
      icon: <Activity size={24} />, 
      description: 'Explore external system integrations and OAuth configurations.',
      features: ['OAuth Settings', 'API Access', 'Connected Services', 'Mobile Apps'],
      color: 'indigo',
      status: 'ready',
      category: 'Integration',
      priority: 3
    },
    { 
      name: 'ExternalDataSources', 
      icon: <Database size={24} />, 
      description: 'Analyze connections to external data systems and real-time data access.',
      features: ['External Objects', 'OData', 'Cross-Org', 'Real-time Access'],
      color: 'indigo',
      status: 'ready',
      category: 'Integration',
      priority: 3
    }
  ],
  chargebee: [
    { 
      name: 'Customers', 
      icon: <Users size={24} />, 
      description: 'Analyze customer data structures, subscription patterns, and billing relationships.',
      features: ['Customer Profiles', 'Billing Info', 'Subscriptions', 'Contacts'],
      color: 'green',
      status: 'ready'
    },
    { 
      name: 'Subscriptions', 
      icon: <BarChart3 size={24} />, 
      description: 'Explore subscription models, pricing plans, and lifecycle management structures.',
      features: ['Active Plans', 'Billing Cycles', 'Add-ons', 'Discounts'],
      color: 'orange',
      status: 'ready'
    },
    { 
      name: 'Invoices', 
      icon: <FileText size={24} />, 
      description: 'Deep dive into invoice structures, line items, and billing automation workflows.',
      features: ['Invoice Items', 'Tax Handling', 'Credits', 'Collections'],
      color: 'red',
      status: 'ready'
    },
    { 
      name: 'Items', 
      icon: <Box size={24} />, 
      description: 'Examine your product catalog including plans, add-ons, charges, and pricing structures.',
      features: ['Plans', 'Add-ons', 'Charges', 'Coupons'],
      color: 'indigo',
      status: 'ready'
    },
  ],
  redshift: [
    {
      name: 'Schemas',
      icon: <Database size={24} />,
      description: 'Explore data warehouse schemas, table structures, and column definitions.',
      features: ['Tables', 'Views', 'Schemas', 'Constraints'],
      color: 'gray',
      status: 'coming-soon'
    },
    {
      name: 'Queries',
      icon: <Activity size={24} />,
      description: 'Analyze query patterns, performance metrics, and data access workflows.',
      features: ['Query History', 'Performance', 'Execution Plans', 'Optimization'],
      color: 'yellow',
      status: 'coming-soon'
    }
  ],
  aws: [
    {
      name: 'Resources',
      icon: <Settings size={24} />,
      description: 'Examine AWS resource configurations, tags, and infrastructure relationships.',
      features: ['EC2', 'S3', 'RDS', 'Lambda'],
      color: 'orange',
      status: 'coming-soon'
    },
    {
      name: 'Policies',
      icon: <Shield size={24} />,
      description: 'Analyze IAM policies, security groups, and access control structures.',
      features: ['IAM Roles', 'Policies', 'Security Groups', 'Access Logs'],
      color: 'red',
      status: 'coming-soon'
    }
  ],
};

const PlatformPage = () => {
  const router = useRouter();
  const params = useParams();
  const platformName = params.platformName as keyof typeof metadataTypes;

  const handleTileClick = (metadataType: string, status: string) => {
    if (status === 'ready') {
      router.push(`/platform/${platformName}/${metadataType.toLowerCase()}`);
    }
  };

  const availableMetadata = metadataTypes[platformName] || [];
  const platformDisplayName = platformName?.charAt(0).toUpperCase() + platformName?.slice(1);



  return (
    <div className="metadata-page-container">
      {/* Simplified Header */}
      <div className="metadata-page-header">
        <div className="metadata-header-content">
          <div className="metadata-title-section">
            <h1 className="metadata-page-title">
              {platformDisplayName} Metadata Explorer
            </h1>
          </div>
        </div>
      </div>

      {/* Enhanced Metadata Grid */}
      <div className="metadata-types-section">


        {/* Category-based organization for Salesforce */}
        {platformName === 'salesforce' ? (
          <>
            {['Core Business', 'Automation', 'User Experience', 'Security', 'Analytics', 'Integration'].map(category => {
              const categoryMetadata = availableMetadata.filter(meta => meta.category === category);
              if (categoryMetadata.length === 0) return null;
              
              return (
                <div key={category} className="metadata-category-section">
                  <div className="category-header">
                    <h3 className="category-title">{category}</h3>
                    <span className="category-count">{categoryMetadata.length} types</span>
                  </div>
                  <div className="enhanced-metadata-grid">
                    {categoryMetadata.map((meta, index) => (
                      <div 
                        key={meta.name} 
                        className={`enhanced-metadata-card enhanced-metadata-card--${meta.color} ${meta.status !== 'ready' ? 'disabled' : ''}`}
                        onClick={() => handleTileClick(meta.name, meta.status)}
                        style={{ animationDelay: `${index * 100}ms` }}
                      >
                        <div className="metadata-card-header">
                          <div className="metadata-icon-container">
                            {meta.icon}
                          </div>
                          <div className="metadata-card-status">
                            <span className={`status-badge status-badge--${meta.status}`}>
                              {meta.status === 'ready' ? 'Ready' : 'Coming Soon'}
                            </span>
                          </div>
                        </div>

                        <div className="metadata-card-body">
                          <h3 className="metadata-card-title">{meta.name}</h3>
                          <p className="metadata-card-description">
                            {meta.description}
                          </p>

                          <div className="metadata-features">
                            <h4 className="features-title">Key Features:</h4>
                            <div className="features-list">
                              {meta.features.map((feature, idx) => (
                                <span key={idx} className="feature-tag">
                                  {feature}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>

                        <div className="metadata-card-footer">
                          <div className="metadata-action">
                            <span className="action-text">
                              {meta.status === 'ready' ? `Explore ${meta.name}` : 'Coming Soon'}
                            </span>
                            {meta.status === 'ready' && (
                              <ArrowRight size={18} className="action-arrow" />
                            )}
                          </div>
                        </div>

                        <div className="metadata-card-overlay"></div>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </>
        ) : (
          <div className="enhanced-metadata-grid">
            {availableMetadata.map((meta, index) => (
              <div 
                key={meta.name} 
                className={`enhanced-metadata-card enhanced-metadata-card--${meta.color} ${meta.status !== 'ready' ? 'disabled' : ''}`}
                onClick={() => handleTileClick(meta.name, meta.status)}
                style={{ animationDelay: `${index * 150}ms` }}
              >
                <div className="metadata-card-header">
                  <div className="metadata-icon-container">
                    {meta.icon}
                  </div>
                  <div className="metadata-card-status">
                    <span className={`status-badge status-badge--${meta.status}`}>
                      {meta.status === 'ready' ? 'Ready' : 'Coming Soon'}
                    </span>
                  </div>
                </div>

                <div className="metadata-card-body">
                  <h3 className="metadata-card-title">{meta.name}</h3>
                  <p className="metadata-card-description">
                    {meta.description}
                  </p>

                  <div className="metadata-features">
                    <h4 className="features-title">Key Features:</h4>
                    <div className="features-list">
                      {meta.features.map((feature, idx) => (
                        <span key={idx} className="feature-tag">
                          {feature}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="metadata-card-footer">
                  <div className="metadata-action">
                    <span className="action-text">
                      {meta.status === 'ready' ? `Explore ${meta.name}` : 'Coming Soon'}
                    </span>
                    {meta.status === 'ready' && (
                      <ArrowRight size={18} className="action-arrow" />
                    )}
                  </div>
                </div>

                <div className="metadata-card-overlay"></div>
              </div>
            ))}
          </div>
        )}

        {availableMetadata.length === 0 && (
          <div className="empty-state">
            <Database size={48} className="empty-icon" />
            <h3 className="empty-title">No Metadata Types Available</h3>
            <p className="empty-description">
              Metadata types for {platformDisplayName} are being configured. Please check back soon.
            </p>
          </div>
        )}
      </div>


    </div>
  );
};

export default PlatformPage; 