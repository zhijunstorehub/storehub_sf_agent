'use client';

import React, { useState } from 'react';
import { Bot, MessageSquare, Minimize2, Maximize2 } from 'lucide-react';

/**
 * Demo component showing different AI Assistant UI patterns
 * This is for demonstration purposes to show the user different options
 */

export const AIAssistantBottomDrawer = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <>
      {/* Bottom Drawer Toggle */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="ai-assistant-bottom-toggle"
        title="AI Assistant (Bottom Drawer)"
      >
        <MessageSquare size={24} />
      </button>

      {/* Bottom Drawer */}
      <div className={`ai-assistant-bottom-drawer ${isOpen ? 'open' : ''} ${isExpanded ? 'expanded' : ''}`}>
        <div className="bottom-drawer-header">
          <div className="bottom-drawer-title">
            <Bot size={16} />
            <span>AI Assistant</span>
          </div>
          <div className="bottom-drawer-controls">
            <button onClick={() => setIsExpanded(!isExpanded)}>
              {isExpanded ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
            </button>
            <button onClick={() => setIsOpen(false)}>×</button>
          </div>
        </div>
        <div className="bottom-drawer-content">
          <p>Chat interface would go here...</p>
        </div>
      </div>
    </>
  );
};

export const AIAssistantFloatingWindow = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [position, setPosition] = useState({ x: 100, y: 100 });
  const [isDragging, setIsDragging] = useState(false);

  const handleMouseDown = (e: React.MouseEvent) => {
    setIsDragging(true);
    // Implement dragging logic here
  };

  return (
    <>
      {/* Floating Window Toggle */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="ai-assistant-float-toggle"
        title="AI Assistant (Floating)"
      >
        <Bot size={24} />
      </button>

      {/* Floating Window */}
      {isOpen && (
        <div 
          className="ai-assistant-floating"
          style={{ left: position.x, top: position.y }}
        >
          <div className="floating-header" onMouseDown={handleMouseDown}>
            <div className="floating-title">
              <Bot size={16} />
              <span>AI Assistant</span>
            </div>
            <button onClick={() => setIsOpen(false)}>×</button>
          </div>
          <div className="floating-content">
            <p>Draggable chat window...</p>
          </div>
        </div>
      )}
    </>
  );
};