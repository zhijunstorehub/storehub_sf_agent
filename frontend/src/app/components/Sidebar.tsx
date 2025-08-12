'use client';

import React, { useState, useMemo } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { 
  Search, 
  ChevronDown, 
  ChevronRight,
  Database,
  MessageCircle,
  CreditCard,
  BarChart3,
  Megaphone,
  Target,
  Settings,
  Bot,
  Globe,
  Bookmark,
  FileText,
  GitBranch,
  CheckSquare,
  PieChart,
  Monitor,
  Zap,
  Users,
  Shield,
  Link,
  Menu,
  Pin,
  PinOff
} from 'lucide-react';

interface NavigationItem {
  id: string;
  label: string;
  icon?: React.ReactNode;
  path?: string;
  children?: NavigationItem[];
  metadata?: {
    count?: number;
    status?: 'active' | 'inactive' | 'pending';
  };
}

const navigationStructure: NavigationItem[] = [
  {
    id: 'platforms',
    label: 'Platforms',
    icon: <Database size={16} />,
    children: [
      {
        id: 'salesforce',
        label: 'Salesforce',
        icon: <div className="platform-icon salesforce">SF</div>,
        path: '/platform/salesforce',
        children: [
          {
            id: 'objects',
            label: 'Objects',
            icon: <FileText size={14} />,
            path: '/platform/salesforce/objects',
            metadata: { count: 11 }
          },
          {
            id: 'flows',
            label: 'Flows',
            icon: <GitBranch size={14} />,
            path: '/platform/salesforce/flows',
            metadata: { count: 445 }
          },
          {
            id: 'validation-rules',
            label: 'Validation Rules',
            icon: <CheckSquare size={14} />,
            path: '/platform/salesforce/validation-rules',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'reports',
            label: 'Reports',
            icon: <PieChart size={14} />,
            path: '/platform/salesforce/reports',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'dashboards',
            label: 'Dashboards',
            icon: <Monitor size={14} />,
            path: '/platform/salesforce/dashboards',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'apex-classes',
            label: 'Apex Classes',
            icon: <Zap size={14} />,
            path: '/platform/salesforce/apex-classes',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'profiles',
            label: 'Profiles',
            icon: <Users size={14} />,
            path: '/platform/salesforce/profiles',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'permission-sets',
            label: 'Permission Sets',
            icon: <Shield size={14} />,
            path: '/platform/salesforce/permission-sets',
            metadata: { count: 0, status: 'pending' }
          }
        ]
      },
      {
        id: 'intercom',
        label: 'Intercom',
        icon: <MessageCircle size={16} />,
        path: '/platform/intercom',
        metadata: { status: 'pending' }
      },
      {
        id: 'chargebee',
        label: 'Chargebee',
        icon: <CreditCard size={16} />,
        path: '/platform/chargebee',
        children: [
          {
            id: 'customers',
            label: 'Customers',
            icon: <Users size={14} />,
            path: '/platform/chargebee/customers',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'subscriptions',
            label: 'Subscriptions',
            icon: <BarChart3 size={14} />,
            path: '/platform/chargebee/subscriptions',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'invoices',
            label: 'Invoices',
            icon: <FileText size={14} />,
            path: '/platform/chargebee/invoices',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'plans',
            label: 'Plans',
            icon: <Monitor size={14} />,
            path: '/platform/chargebee/plans',
            metadata: { count: 0, status: 'pending' }
          },
          {
            id: 'events',
            label: 'Events',
            icon: <Zap size={14} />,
            path: '/platform/chargebee/events',
            metadata: { count: 0, status: 'pending' }
          }
        ]
      },
      {
        id: 'redshift',
        label: 'Redshift',
        icon: <Database size={16} />,
        path: '/platform/redshift',
        metadata: { status: 'pending' }
      },
      {
        id: 'bigquery',
        label: 'BigQuery',
        icon: <Database size={16} />,
        path: '/platform/bigquery',
        metadata: { status: 'pending' }
      },
      {
        id: 'metabase',
        label: 'Metabase',
        icon: <BarChart3 size={16} />,
        path: '/platform/metabase',
        metadata: { status: 'pending' }
      },
      {
        id: 'meta-ads',
        label: 'Meta Ads',
        icon: <Megaphone size={16} />,
        path: '/platform/meta-ads',
        metadata: { status: 'pending' }
      },
      {
        id: 'google-ads',
        label: 'Google Ads',
        icon: <Megaphone size={16} />,
        path: '/platform/google-ads',
        metadata: { status: 'pending' }
      },
      {
        id: 'microsoft-ads',
        label: 'Microsoft Ads',
        icon: <Megaphone size={16} />,
        path: '/platform/microsoft-ads',
        metadata: { status: 'pending' }
      },
      {
        id: 'tiktok-ads',
        label: 'TikTok Ads',
        icon: <Megaphone size={16} />,
        path: '/platform/tiktok-ads',
        metadata: { status: 'pending' }
      },
      {
        id: 'userflow',
        label: 'Userflow',
        icon: <Target size={16} />,
        path: '/platform/userflow',
        metadata: { status: 'pending' }
      },
      {
        id: 'mixpanel',
        label: 'Mixpanel',
        icon: <Target size={16} />,
        path: '/platform/mixpanel',
        metadata: { status: 'pending' }
      }
    ]
  },
  {
    id: 'administration',
    label: 'Administration',
    icon: <Settings size={16} />,
    children: [
      {
        id: 'settings',
        label: 'Settings',
        icon: <Settings size={14} />,
        path: '/settings'
      },
      {
        id: 'analysis-status',
        label: 'Analysis Status',
        icon: <BarChart3 size={14} />,
        path: '/analysis-status'
      },
      {
        id: 'ai-assistant',
        label: 'AI Assistant',
        icon: <Bot size={14} />,
        path: '/ai-assistant'
      }
    ]
  },
  {
    id: 'search-discovery',
    label: 'Search & Discovery',
    icon: <Globe size={16} />,
    children: [
      {
        id: 'global-search',
        label: 'Global Search',
        icon: <Search size={14} />,
        path: '/search'
      },
      {
        id: 'saved-searches',
        label: 'Saved Searches',
        icon: <Bookmark size={14} />,
        path: '/saved-searches'
      }
    ]
  }
];

interface SidebarProps {
  onCollapseChange?: (collapsed: boolean) => void;
  isPinned?: boolean;
  onPinChange?: (pinned: boolean) => void;
}

export default function Sidebar({ onCollapseChange, isPinned = false, onPinChange }: SidebarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState('');
  const [isCollapsed, setIsCollapsed] = useState(!isPinned);
  const [isHovering, setIsHovering] = useState(false);

  // Update collapsed state when pinned state changes
  React.useEffect(() => {
    setIsCollapsed(!isPinned);
  }, [isPinned]);

  // Notify parent when collapse state changes
  React.useEffect(() => {
    const actuallyCollapsed = isPinned ? false : (isCollapsed && !isHovering);
    onCollapseChange?.(actuallyCollapsed);
  }, [isCollapsed, isHovering, isPinned, onCollapseChange]);

  const toggleExpanded = (itemId: string) => {
    const newExpanded = new Set(expandedItems);
    if (newExpanded.has(itemId)) {
      newExpanded.delete(itemId);
    } else {
      newExpanded.add(itemId);
    }
    setExpandedItems(newExpanded);
  };

  const handleNavigation = (path: string) => {
    router.push(path);
  };

  const shouldShowExpanded = isPinned || isHovering || !isCollapsed;

  const handleTogglePin = () => {
    onPinChange?.(!isPinned);
  };

  const filteredNavigation = useMemo(() => {
    if (!searchQuery.trim()) return navigationStructure;
    
    const filterItems = (items: NavigationItem[]): NavigationItem[] => {
      return items.reduce((acc: NavigationItem[], item) => {
        const matchesSearch = item.label.toLowerCase().includes(searchQuery.toLowerCase());
        const filteredChildren = item.children ? filterItems(item.children) : [];
        
        if (matchesSearch || filteredChildren.length > 0) {
          acc.push({
            ...item,
            children: filteredChildren.length > 0 ? filteredChildren : item.children
          });
        }
        
        return acc;
      }, []);
    };
    
    return filterItems(navigationStructure);
  }, [searchQuery]);

  const renderNavigationItem = (item: NavigationItem, level: number = 0) => {
    const isExpanded = expandedItems.has(item.id);
    const isActive = pathname === item.path;
    const hasChildren = item.children && item.children.length > 0;
    
    return (
      <div key={item.id} className="nav-item-container">
        <div 
          className={`nav-item level-${level} ${isActive ? 'active' : ''} ${hasChildren ? 'has-children' : ''}`}
          title={isCollapsed && !isHovering ? item.label : undefined}
          onClick={() => {
            if (item.path) {
              handleNavigation(item.path);
            }
            if (hasChildren) {
              toggleExpanded(item.id);
            }
          }}
        >
          <div className="nav-item-content">
            <div className="nav-item-left">
              {hasChildren && shouldShowExpanded && (
                <button className="expand-toggle">
                  {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                </button>
              )}
              {item.icon && <span className="nav-icon">{item.icon}</span>}
              {shouldShowExpanded && <span className="nav-label">{item.label}</span>}
            </div>
            
            {item.metadata && shouldShowExpanded && (
              <div className="nav-metadata">
                {item.metadata.count !== undefined && (
                  <span className="nav-count">{item.metadata.count}</span>
                )}
                {item.metadata.status && item.metadata.status !== 'active' && (
                  <span className={`nav-status ${item.metadata.status}`}>
                    {item.metadata.status}
                  </span>
                )}
              </div>
            )}
          </div>
        </div>
        
        {hasChildren && isExpanded && shouldShowExpanded && (
          <div className="nav-children">
            {item.children!.map((child) => renderNavigationItem(child, level + 1))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div 
      className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}
      onMouseEnter={() => setIsHovering(true)}
      onMouseLeave={() => setIsHovering(false)}
    >
      <div className="sidebar-header">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <BarChart3 size={20} />
          </div>
          {shouldShowExpanded && <h2>Metadata Explorer</h2>}
        </div>
        {shouldShowExpanded && (
          <button 
            className="pin-toggle-btn"
            onClick={handleTogglePin}
            title={isPinned ? "Auto-collapse sidebar" : "Keep sidebar open"}
          >
            {isPinned ? <PinOff size={16} /> : <Pin size={16} />}
          </button>
        )}
      </div>
      
      {shouldShowExpanded && (
        <div className="sidebar-search">
          <div className="search-input-wrapper">
            <Search size={16} className="search-icon" />
            <input
              type="text"
              placeholder="Search navigation..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="sidebar-search-input"
            />
          </div>
        </div>
      )}
      
      <div className="sidebar-content">
        <nav className="sidebar-nav">
          {filteredNavigation.map((item) => renderNavigationItem(item))}
        </nav>
      </div>
    </div>
  );
}
