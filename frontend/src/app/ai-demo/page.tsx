'use client';

import React from 'react';
import AIAssistant from '../components/AIAssistant';
import { AIAssistantBottomDrawer, AIAssistantFloatingWindow } from '../components/AIAssistantVariants';

export default function AIDemoPage() {
  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold mb-8">AI Assistant UI Patterns Demo</h1>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white p-6 rounded-lg shadow-sm border">
            <h2 className="text-xl font-semibold mb-4 text-green-600">✅ Side Panel (Current)</h2>
            <div className="space-y-3 text-sm">
              <p><strong>Pros:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Non-blocking workflow</li>
                <li>Maintains context</li>
                <li>Resizable width</li>
                <li>Professional feel</li>
              </ul>
              <p><strong>Cons:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Takes screen space</li>
                <li>Mobile limitations</li>
              </ul>
            </div>
            <div className="mt-4 text-center">
              <p className="text-orange-600 font-medium">👉 Current Implementation</p>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border">
            <h2 className="text-xl font-semibold mb-4 text-blue-600">📱 Bottom Drawer</h2>
            <div className="space-y-3 text-sm">
              <p><strong>Pros:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Mobile-friendly</li>
                <li>Expandable height</li>
                <li>Compact when collapsed</li>
                <li>Familiar pattern</li>
              </ul>
              <p><strong>Cons:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Limited horizontal space</li>
                <li>Can cover content</li>
              </ul>
            </div>
            <div className="mt-4 text-center">
              <p className="text-blue-600 font-medium">📱 Demo Available</p>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border">
            <h2 className="text-xl font-semibold mb-4 text-purple-600">🎯 Floating Window</h2>
            <div className="space-y-3 text-sm">
              <p><strong>Pros:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>User-controlled position</li>
                <li>Minimizable</li>
                <li>Flexible sizing</li>
                <li>Chat-like experience</li>
              </ul>
              <p><strong>Cons:</strong></p>
              <ul className="list-disc list-inside space-y-1 text-gray-600">
                <li>Can feel cluttered</li>
                <li>Complex to implement</li>
              </ul>
            </div>
            <div className="mt-4 text-center">
              <p className="text-purple-600 font-medium">🎯 Demo Available</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-sm border mb-8">
          <h2 className="text-2xl font-semibold mb-4">🎨 Recommendations</h2>
          <div className="space-y-4">
            <div className="border-l-4 border-green-500 pl-4">
              <h3 className="font-semibold text-green-700">For Metadata Exploration (Recommended)</h3>
              <p className="text-gray-600">
                <strong>Side Panel</strong> - Perfect for metadata analysis as users need to see both the data and chat simultaneously. 
                Non-intrusive and maintains workflow context.
              </p>
            </div>
            <div className="border-l-4 border-blue-500 pl-4">
              <h3 className="font-semibold text-blue-700">For Mobile/Quick Questions</h3>
              <p className="text-gray-600">
                <strong>Bottom Drawer</strong> - Great for mobile devices and quick queries. 
                Expandable design allows for detailed conversations when needed.
              </p>
            </div>
            <div className="border-l-4 border-purple-500 pl-4">
              <h3 className="font-semibold text-purple-700">For Power Users</h3>
              <p className="text-gray-600">
                <strong>Floating Window</strong> - Allows maximum customization and can be positioned anywhere. 
                Best for users who want full control over their workspace.
              </p>
            </div>
          </div>
        </div>

        <div className="text-center">
          <p className="text-gray-600 mb-4">Try the demo patterns using the buttons in the corners:</p>
          <div className="flex justify-center space-x-4 text-sm">
            <span className="bg-orange-100 px-3 py-1 rounded-full">🤖 Orange (Right): Side Panel</span>
            <span className="bg-blue-100 px-3 py-1 rounded-full">💬 Blue (Left): Bottom Drawer</span>
            <span className="bg-purple-100 px-3 py-1 rounded-full">🎯 Purple (Left): Floating</span>
          </div>
        </div>
      </div>

      {/* All three patterns for demo */}
      <AIAssistant mode="sidepanel" />
      <AIAssistantBottomDrawer />
      <AIAssistantFloatingWindow />
    </div>
  );
}