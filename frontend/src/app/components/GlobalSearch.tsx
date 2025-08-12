'use client';

import React, { useState, useEffect, useRef } from 'react';
import { Search, ArrowRight, Database, FileText, GitBranch } from 'lucide-react';
import { useRouter } from 'next/navigation';

interface SearchResult {
  id: string;
  title: string;
  type: 'platform' | 'metadata_type' | 'object' | 'flow' | 'field';
  path: string;
  platform: string;
  description?: string;
  metadata?: {
    count?: number;
    lastModified?: string;
  };
}

// Mock search results - in real implementation, this would come from your API
const mockSearchResults: SearchResult[] = [
  {
    id: 'salesforce-platform',
    title: 'Salesforce',
    type: 'platform',
    path: '/platform/salesforce',
    platform: 'Salesforce',
    description: 'CRM platform with 11 objects and 445 flows'
  },
  {
    id: 'salesforce-flows',
    title: 'Flows',
    type: 'metadata_type',
    path: '/platform/salesforce/flows',
    platform: 'Salesforce',
    description: '445 automation flows',
    metadata: { count: 445 }
  },
  {
    id: 'account-object',
    title: 'Account',
    type: 'object',
    path: '/platform/salesforce/objects/Account',
    platform: 'Salesforce',
    description: 'Standard Salesforce object with 247 fields'
  },
  {
    id: 'account-management-flow',
    title: 'Account Management - Post Onboarding Complete Survey',
    type: 'flow',
    path: '/platform/salesforce/flows/AM_Post_Onboarding_Complete_Survey',
    platform: 'Salesforce',
    description: 'AutoLaunchedFlow - Exclude TH/PH fix'
  }
];

const getResultIcon = (type: string) => {
  switch (type) {
    case 'platform':
      return <Database size={16} />;
    case 'metadata_type':
      return <FileText size={16} />;
    case 'object':
      return <FileText size={16} />;
    case 'flow':
      return <GitBranch size={16} />;
    default:
      return <Search size={16} />;
  }
};

interface GlobalSearchProps {
  sidebarCollapsed?: boolean;
}

export default function GlobalSearch({ sidebarCollapsed = false }: GlobalSearchProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const searchRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  useEffect(() => {
    if (query.trim().length >= 2) {
      // Filter mock results based on query
      const filteredResults = mockSearchResults.filter(result =>
        result.title.toLowerCase().includes(query.toLowerCase()) ||
        result.description?.toLowerCase().includes(query.toLowerCase())
      );
      setResults(filteredResults);
      setIsOpen(true);
      setSelectedIndex(0);
    } else {
      setResults([]);
      setIsOpen(false);
    }
  }, [query]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setIsOpen(false);
        inputRef.current?.blur();
        return;
      }

      if (!isOpen || results.length === 0) return;

      if (event.key === 'ArrowDown') {
        event.preventDefault();
        setSelectedIndex(prev => (prev + 1) % results.length);
      } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        setSelectedIndex(prev => (prev - 1 + results.length) % results.length);
      } else if (event.key === 'Enter') {
        event.preventDefault();
        handleResultClick(results[selectedIndex]);
      }
    };

    // Global keyboard shortcut (Cmd/Ctrl + K)
    const handleGlobalKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key === 'k') {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('keydown', handleGlobalKeyDown);

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('keydown', handleGlobalKeyDown);
    };
  }, [isOpen, results, selectedIndex]);

  const handleResultClick = (result: SearchResult) => {
    router.push(result.path);
    setIsOpen(false);
    setQuery('');
    inputRef.current?.blur();
  };

  return (
    <div 
      className={`global-search ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`} 
      ref={searchRef}
    >
      <div className="search-input-wrapper">
        <Search size={16} className="search-icon" />
        <input
          ref={inputRef}
          type="text"
          placeholder="Search everything... (⌘K)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="global-search-input"
          onFocus={() => query.trim().length >= 2 && setIsOpen(true)}
        />
      </div>

      {isOpen && results.length > 0 && (
        <div className="search-results-dropdown">
          <div className="search-results-header">
            <span>Search Results</span>
            <span className="results-count">{results.length} found</span>
          </div>
          
          <div className="search-results-list">
            {results.map((result, index) => (
              <div
                key={result.id}
                className={`search-result-item ${index === selectedIndex ? 'selected' : ''}`}
                onClick={() => handleResultClick(result)}
                onMouseEnter={() => setSelectedIndex(index)}
              >
                <div className="result-icon">
                  {getResultIcon(result.type)}
                </div>
                <div className="result-content">
                  <div className="result-title">{result.title}</div>
                  <div className="result-meta">
                    <span className="result-platform">{result.platform}</span>
                    {result.description && (
                      <>
                        <span className="result-separator">•</span>
                        <span className="result-description">{result.description}</span>
                      </>
                    )}
                  </div>
                </div>
                <div className="result-action">
                  <ArrowRight size={14} />
                </div>
              </div>
            ))}
          </div>
          
          <div className="search-results-footer">
            <span>Use ↑↓ to navigate, Enter to select, Esc to close</span>
          </div>
        </div>
      )}
    </div>
  );
}
