'use client';

import "./globals.css";
import React from 'react';
import MainLayout from './components/MainLayout';
import GlobalSearch from './components/GlobalSearch';
import AIAssistant from './components/AIAssistant';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>
        <MainLayout>
          <div className="page-content">
            {children}
          </div>
          <AIAssistant />
        </MainLayout>
      </body>
    </html>
  )
}
