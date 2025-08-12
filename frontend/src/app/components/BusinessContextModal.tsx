'use client';

import React, { useState } from 'react';
import { X, BookOpen, Sparkles, AlertCircle } from 'lucide-react';

interface BusinessContextModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (context: string, selectedFields: string[]) => void;
  selectedFields: string[];
  objectName: string;
}

const BusinessContextModal: React.FC<BusinessContextModalProps> = ({
  isOpen,
  onClose,
  onSubmit,
  selectedFields,
  objectName
}) => {
  const [contextText, setContextText] = useState('');
  const [useTemplate, setUseTemplate] = useState(false);

  // Template for different objects
  const getTemplate = (objectName: string) => {
    switch (objectName.toLowerCase()) {
      case 'opportunity':
        return `# ${objectName} Analysis - Business Context

## Sales Process Overview
- Sales stages and pipeline management
- Key performance metrics (ARR, ACV, conversion rates)
- Territory and quota management processes

## Business Terminology & Abbreviations
- ARR: Annual Recurring Revenue
- ACV: Annual Contract Value
- BANT: Budget, Authority, Need, Timeline
- SQL: Sales Qualified Lead
- Deal Desk: Review process for large deals

## Product Lines & Solutions
- Enterprise vs SMB customer segments
- Professional services and training offerings
- Competitive landscape and positioning

## Custom Business Processes
- Approval workflows for non-standard deals
- Integration with marketing automation
- Revenue recognition and financial reporting

## Field Naming Conventions
- Custom fields (ending with __c) specific to your org
- Date fields tracking sales milestones
- Amount fields for different revenue calculations

Please customize this template with your organization's specific terminology and processes.`;

      case 'account':
        return `# ${objectName} Analysis - Business Context

## Customer Segmentation
- Enterprise vs SMB classification criteria
- Geographic territories and market segments
- Industry verticals and use cases

## Account Management
- Customer success and retention processes
- Upselling and cross-selling strategies
- Support tier and service level agreements

## Business Terminology
- Customer health scores and metrics
- Account hierarchy and relationship mapping
- Integration with external systems (CRM, ERP)

Please customize this template with your organization's specific terminology and processes.`;

      default:
        return `# ${objectName} Analysis - Business Context

## Business Process Overview
Describe how this ${objectName} object fits into your business processes.

## Terminology & Abbreviations
List any organization-specific terms, abbreviations, or naming conventions.

## Custom Fields & Processes
Explain any custom fields, workflows, or business logic specific to your organization.

## Integration Points
Describe how this object integrates with other systems or processes.

Please customize this template with your organization's specific terminology and processes.`;
    }
  };

  const handleUseTemplate = () => {
    setContextText(getTemplate(objectName));
    setUseTemplate(true);
  };

  const handleSubmit = () => {
    if (contextText.trim()) {
      onSubmit(contextText, selectedFields);
      onClose();
    }
  };

  const handleClear = () => {
    setContextText('');
    setUseTemplate(false);
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content business-context-modal">
        <div className="modal-header">
          <div className="modal-title">
            <BookOpen size={20} />
            <span>Define Business Context</span>
          </div>
          <button onClick={onClose} className="modal-close">
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          <div className="context-info">
            <AlertCircle size={16} />
            <span>
              Provide business context to improve AI analysis accuracy for {selectedFields.length} selected {objectName} field{selectedFields.length > 1 ? 's' : ''}
            </span>
          </div>

          <div className="template-section">
            <div className="template-options">
              <button 
                onClick={handleUseTemplate}
                className="template-button"
                disabled={useTemplate}
              >
                <BookOpen size={16} />
                Use {objectName} Template
              </button>
              {contextText && (
                <button onClick={handleClear} className="clear-button">
                  Clear
                </button>
              )}
            </div>
          </div>

          <div className="context-input-section">
            <label htmlFor="context-text">Business Context & Terminology</label>
            <textarea
              id="context-text"
              value={contextText}
              onChange={(e) => setContextText(e.target.value)}
              placeholder={`Provide context for ${objectName} field analysis:

• Business terminology and abbreviations
• Custom processes and workflows  
• Field naming conventions
• Integration points with other systems
• Industry-specific requirements

The more specific context you provide, the more accurate the AI analysis will be.`}
              rows={12}
              className="context-textarea"
            />
            <div className="character-count">
              {contextText.length} characters
            </div>
          </div>

          <div className="context-tips">
            <h4>💡 Tips for Better Analysis:</h4>
            <ul>
              <li>Define organization-specific abbreviations and terminology</li>
              <li>Explain custom business processes and workflows</li>
              <li>Describe field naming conventions used in your org</li>
              <li>Mention integration points with other systems</li>
              <li>Include industry-specific context when relevant</li>
            </ul>
          </div>
        </div>

        <div className="modal-footer">
          <button onClick={onClose} className="cancel-button">
            Cancel
          </button>
          <button 
            onClick={handleSubmit} 
            className="primary-button"
            disabled={!contextText.trim()}
          >
            <Sparkles size={16} />
            Start Contextual Analysis
          </button>
        </div>
      </div>

      <style jsx>{`
        .modal-overlay {
          position: fixed;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: var(--bg-overlay);
          display: flex;
          justify-content: center;
          align-items: center;
          z-index: 1000;
          animation: fadeInUp 0.3s ease-out;
        }

        .business-context-modal {
          width: 90%;
          max-width: 800px;
          max-height: 90vh;
          overflow-y: auto;
          background: var(--bg-card);
          border: 1px solid var(--gray-200);
          border-radius: var(--radius-xl);
          box-shadow: var(--shadow-xl);
          animation: fadeInUp 0.4s ease-out;
        }

        .modal-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: var(--spacing-6);
          border-bottom: 1px solid var(--gray-200);
          background: var(--gray-50);
        }

        .modal-title {
          display: flex;
          align-items: center;
          gap: var(--spacing-2);
          font-size: var(--font-size-xl);
          font-weight: 600;
          color: var(--text-primary);
          font-family: var(--font-primary);
        }

        .modal-close {
          background: var(--bg-card);
          border: 1px solid var(--gray-300);
          border-radius: var(--radius-md);
          cursor: pointer;
          color: var(--text-secondary);
          padding: var(--spacing-2);
          transition: all var(--transition-normal);
          box-shadow: var(--shadow-sm);
        }

        .modal-close:hover {
          background: var(--gray-100);
          border-color: var(--gray-400);
          color: var(--text-primary);
        }

        .modal-body {
          padding: var(--spacing-6);
        }

        .context-info {
          display: flex;
          align-items: center;
          gap: var(--spacing-2);
          padding: var(--spacing-3);
          background: rgba(33, 150, 243, 0.1);
          border: 1px solid rgba(33, 150, 243, 0.3);
          border-radius: var(--radius-lg);
          margin-bottom: var(--spacing-6);
          font-size: var(--font-size-sm);
          color: var(--secondary-blue);
        }

        .template-section {
          margin-bottom: 20px;
        }

        .template-options {
          display: flex;
          gap: 12px;
        }

        .template-button {
          display: flex;
          align-items: center;
          gap: var(--spacing-2);
          padding: var(--spacing-2) var(--spacing-4);
          background: var(--bg-card);
          border: 1px solid var(--gray-300);
          border-radius: var(--radius-lg);
          cursor: pointer;
          font-size: var(--font-size-sm);
          font-family: var(--font-primary);
          color: var(--text-primary);
          transition: all var(--transition-normal);
          box-shadow: var(--shadow-sm);
        }

        .template-button:hover:not(:disabled) {
          background: var(--gray-50);
          border-color: var(--primary-brand);
          color: var(--primary-brand);
        }

        .template-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          background: var(--gray-100);
        }

        .clear-button {
          padding: var(--spacing-2) var(--spacing-4);
          background: rgba(244, 67, 54, 0.1);
          border: 1px solid rgba(244, 67, 54, 0.3);
          border-radius: var(--radius-lg);
          cursor: pointer;
          font-size: var(--font-size-sm);
          font-family: var(--font-primary);
          color: var(--error-red);
          transition: all var(--transition-normal);
        }

        .clear-button:hover {
          background: rgba(244, 67, 54, 0.2);
          border-color: var(--error-red);
        }

        .context-input-section {
          margin-bottom: 20px;
        }

        .context-input-section label {
          display: block;
          margin-bottom: var(--spacing-2);
          font-weight: 500;
          color: var(--text-primary);
          font-family: var(--font-primary);
          font-size: var(--font-size-sm);
        }

        .context-textarea {
          width: 100%;
          padding: var(--spacing-3);
          background: var(--bg-card);
          border: 1px solid var(--gray-300);
          border-radius: var(--radius-lg);
          font-family: var(--font-mono);
          font-size: var(--font-size-sm);
          line-height: 1.5;
          resize: vertical;
          color: var(--text-primary);
          transition: all var(--transition-normal);
          box-shadow: var(--shadow-sm);
        }

        .context-textarea::placeholder {
          color: var(--text-muted);
        }

        .context-textarea:focus {
          outline: none;
          border-color: var(--primary-brand);
          box-shadow: 0 0 0 3px rgba(255, 107, 0, 0.1);
        }

        .character-count {
          font-size: var(--font-size-xs);
          color: var(--text-muted);
          text-align: right;
          margin-top: var(--spacing-1);
        }

        .context-tips {
          background: rgba(76, 175, 80, 0.05);
          padding: var(--spacing-4);
          border-radius: var(--radius-lg);
          border-left: 4px solid var(--success-green);
          margin-top: var(--spacing-6);
        }

        .context-tips h4 {
          margin: 0 0 var(--spacing-2) 0;
          font-size: var(--font-size-sm);
          color: var(--text-primary);
          font-family: var(--font-primary);
        }

        .context-tips ul {
          margin: 0;
          padding-left: var(--spacing-4);
          font-size: var(--font-size-xs);
          color: var(--text-secondary);
        }

        .context-tips li {
          margin-bottom: var(--spacing-1);
        }

        .modal-footer {
          display: flex;
          justify-content: flex-end;
          gap: var(--spacing-3);
          padding: var(--spacing-6);
          border-top: 1px solid var(--gray-200);
          background: var(--gray-50);
        }

        .cancel-button {
          padding: var(--spacing-3) var(--spacing-6);
          background: var(--bg-card);
          border: 1px solid var(--gray-300);
          border-radius: var(--radius-lg);
          cursor: pointer;
          font-size: var(--font-size-sm);
          font-family: var(--font-primary);
          color: var(--text-primary);
          transition: all var(--transition-normal);
          box-shadow: var(--shadow-sm);
        }

        .cancel-button:hover {
          background: var(--gray-100);
          border-color: var(--gray-400);
        }

        .primary-button {
          display: flex;
          align-items: center;
          gap: var(--spacing-2);
          padding: var(--spacing-3) var(--spacing-6);
          background: var(--primary-brand);
          color: var(--text-white);
          border: 1px solid var(--primary-brand);
          border-radius: var(--radius-lg);
          cursor: pointer;
          font-size: var(--font-size-sm);
          font-family: var(--font-primary);
          font-weight: 600;
          transition: all var(--transition-normal);
          box-shadow: var(--shadow-sm);
        }

        .primary-button:hover:not(:disabled) {
          background: var(--primary-dark);
          border-color: var(--primary-dark);
          box-shadow: var(--shadow-md);
          transform: translateY(-1px);
        }

        .primary-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          background: var(--gray-400);
          border-color: var(--gray-400);
        }
      `}</style>
    </div>
  );
};

export default BusinessContextModal;