'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import Image from 'next/image';
import { ArrowRight, Database, BarChart3, Settings } from 'lucide-react';
import { platforms } from './platforms';

const PlatformsPage = () => {
    const router = useRouter();
    const handleTileClick = (href: string) => {
        router.push(href);
    };

    const getPlatformDescription = (platformName: string) => {
        switch(platformName) {
            case 'Salesforce':
                return 'Analyze CRM data, custom objects, and field relationships. Explore your sales pipeline and customer data structure.';
            case 'Chargebee':
                return 'Examine subscription billing metadata, pricing models, and customer lifecycle data structures.';
            case 'Redshift':
                return 'Investigate data warehouse schemas, table relationships, and analytical data structures.';
            case 'AWS':
                return 'Explore cloud infrastructure metadata, resource configurations, and service architectures.';
            default:
                return `Analyze and manage your ${platformName} metadata.`;
        }
    };

    const getPlatformIcon = (platformName: string) => {
        switch(platformName) {
            case 'Salesforce':
                return <Database size={20} className="platform-icon" />;
            case 'Chargebee':
                return <BarChart3 size={20} className="platform-icon" />;
            case 'Redshift':
                return <Database size={20} className="platform-icon" />;
            case 'AWS':
                return <Settings size={20} className="platform-icon" />;
            default:
                return <Database size={20} className="platform-icon" />;
        }
    };

    const getPlatformColor = (platformName: string) => {
        switch(platformName) {
            case 'Salesforce':
                return 'salesforce';
            case 'Chargebee':
                return 'chargebee';
            case 'Redshift':
                return 'redshift';
            case 'AWS':
                return 'aws';
            default:
                return 'default';
        }
    };

    return (
        <div className="platforms-container">
            <div className="platforms-header">
                <div className="platforms-header-content">
                    <h1 className="platforms-title">Choose Your Platform</h1>
                    <p className="platforms-subtitle">
                        Select a platform to begin analyzing your metadata and exploring data relationships.
                    </p>
                </div>
                <div className="platforms-stats">
                    <div className="stat-item">
                        <span className="stat-number">{platforms.length}</span>
                        <span className="stat-label">Platforms</span>
                    </div>
                    <div className="stat-item">
                        <span className="stat-number">Ready</span>
                        <span className="stat-label">Status</span>
                    </div>
                </div>
            </div>

            <div className="platforms-grid">
                {platforms.map((platform, index) => (
                    <div 
                        key={platform.name} 
                        className={`platform-card platform-card--${getPlatformColor(platform.name)}`}
                        onClick={() => handleTileClick(platform.href)}
                        style={{ animationDelay: `${index * 100}ms` }}
                    >
                        <div className="platform-card-header">
                            <div className="platform-logo-container">
                                <Image 
                                    src={platform.logo} 
                                    alt={`${platform.name} logo`} 
                                    width={32} 
                                    height={32}
                                    className="platform-logo"
                                />
                                {getPlatformIcon(platform.name)}
                            </div>
                            <div className="platform-status">
                                <div className="status-indicator active"></div>
                                <span className="status-text">Active</span>
                            </div>
                        </div>

                        <div className="platform-card-body">
                            <h3 className="platform-name">{platform.name}</h3>
                            <p className="platform-description">
                                {getPlatformDescription(platform.name)}
                            </p>
                        </div>

                        <div className="platform-card-footer">
                            <div className="platform-action">
                                <span className="action-text">Explore {platform.name}</span>
                                <ArrowRight size={18} className="action-arrow" />
                            </div>
                            <div className="platform-metadata">
                                <span className="metadata-count">Ready to analyze</span>
                            </div>
                        </div>

                        <div className="platform-card-overlay"></div>
                    </div>
                ))}
            </div>

            <div className="platforms-footer">
                <div className="footer-content">
                    <p className="footer-text">
                        Need help getting started? Check out our{' '}
                        <a href="#" className="footer-link">documentation</a> or{' '}
                        <a href="#" className="footer-link">contact support</a>.
                    </p>
                </div>
            </div>
        </div>
    );
};

export default PlatformsPage; 