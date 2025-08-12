'use client';

import React, { useState } from 'react';
import Sidebar from './Sidebar';
import GlobalSearch from './GlobalSearch';

interface MainLayoutProps {
  children: React.ReactNode;
}

export default function MainLayout({ children }: MainLayoutProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(true);
  const [sidebarPinned, setSidebarPinned] = useState(false);

  return (
    <div className="main-layout">
      <Sidebar 
        onCollapseChange={setSidebarCollapsed} 
        isPinned={sidebarPinned}
        onPinChange={setSidebarPinned}
      />
      <GlobalSearch sidebarCollapsed={sidebarCollapsed} />
      <div className={`main-content-wrapper ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
        {children}
      </div>
    </div>
  );
}
