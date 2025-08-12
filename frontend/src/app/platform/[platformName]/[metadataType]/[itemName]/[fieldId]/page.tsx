'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';

type Field = {
  id: string;
  field_name: string;
  field_label?: string;
  data_type: string;
  field_type?: string;
  is_custom: boolean;
  description: string | null;
  ai_description: string | null;
  confidence_score?: number;
  needs_review?: boolean;
  field_length?: number;
  is_required?: boolean;
  is_unique?: boolean;
  help_text?: string;
  default_value?: string;
  reference_to?: string[];
  picklist_values?: (string | {value?: string, label?: string, active?: boolean})[];
  precision_digits?: number;
  scale_digits?: number;
  is_formula?: boolean;
  is_auto_number?: boolean;
  is_encrypted?: boolean;
  is_external_id?: boolean;
};

const FieldDetailPage = () => {
  const params = useParams();
  const { objectName, fieldId } = params;
  const [field, setField] = useState<Field | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchField = async () => {
      try {
        setLoading(true);
        const response = await fetch(`http://localhost:8000/api/metadata/objects/${objectName}/fields/id/${fieldId}`);
        if (!response.ok) {
          throw new Error('Failed to fetch field details');
        }
        const data = await response.json();
        setField(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An unknown error occurred');
      } finally {
        setLoading(false);
      }
    };

    if (objectName && fieldId) {
      fetchField();
    }
  }, [objectName, fieldId]);

  if (loading) return <p>Loading...</p>;
  if (error) return <p className="error-message">{error}</p>;
  if (!field) return <p>Field not found.</p>;

  return (
    <div className="field-detail-container">
      {/* Field Header */}
      <div className="field-detail-header">
        <div className="field-title-section">
          <h1 className="field-detail-title">
            {field.field_name}
            {field.field_label && field.field_label !== field.field_name && (
              <span className="field-detail-label">({field.field_label})</span>
            )}
          </h1>
          
          <div className="field-detail-pills">
            <span className={`detail-pill ${field.is_custom ? 'custom' : 'standard'}`}>
              {field.is_custom ? 'CUSTOM' : 'STANDARD'}
            </span>
            <span className="detail-pill data-type">
              {field.data_type}
              {field.field_length && ` (${field.field_length})`}
              {field.precision_digits && field.scale_digits && ` (${field.precision_digits},${field.scale_digits})`}
            </span>
            {field.is_required && <span className="detail-pill required">REQUIRED</span>}
            {field.is_unique && <span className="detail-pill unique">UNIQUE</span>}
            {field.is_formula && <span className="detail-pill formula">FORMULA</span>}
            {field.is_encrypted && <span className="detail-pill encrypted">ENCRYPTED</span>}
            {field.is_external_id && <span className="detail-pill external-id">EXTERNAL ID</span>}
            {field.reference_to && field.reference_to.length > 0 && (
              <span className="detail-pill lookup">→ {field.reference_to.join(', ')}</span>
            )}
            {field.confidence_score && (
              <span className={`detail-pill confidence ${
                field.confidence_score >= 8 ? 'high' : 
                field.confidence_score >= 6 ? 'medium' : 'low'
              }`}>
                {field.confidence_score}/10
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Field Content */}
      <div className="field-detail-content">
        {/* Descriptions */}
        <div className="detail-section">
          <h2 className="section-title">Description</h2>
          <div className="description-content">
            {field.ai_description && (
              <div className="description-block ai-description">
                <h3 className="description-title">AI Analysis</h3>
                <p className="description-text">{field.ai_description}</p>
              </div>
            )}
            {field.description && (
              <div className="description-block standard-description">
                <h3 className="description-title">Standard Description</h3>
                <p className="description-text">{field.description}</p>
              </div>
            )}
            {!field.ai_description && !field.description && (
              <p className="no-description">No description available</p>
            )}
          </div>
        </div>

        {/* Field Properties */}
        <div className="detail-section">
          <h2 className="section-title">Field Properties</h2>
          <div className="properties-grid">
            <div className="property-item">
              <span className="property-label">Type:</span>
              <span className="property-value">{field.data_type}</span>
            </div>
            {field.field_length && (
              <div className="property-item">
                <span className="property-label">Length:</span>
                <span className="property-value">{field.field_length}</span>
              </div>
            )}
            {field.precision_digits && (
              <div className="property-item">
                <span className="property-label">Precision:</span>
                <span className="property-value">{field.precision_digits}</span>
              </div>
            )}
            {field.scale_digits && (
              <div className="property-item">
                <span className="property-label">Scale:</span>
                <span className="property-value">{field.scale_digits}</span>
              </div>
            )}
            <div className="property-item">
              <span className="property-label">Required:</span>
              <span className="property-value">{field.is_required ? 'Yes' : 'No'}</span>
            </div>
            <div className="property-item">
              <span className="property-label">Unique:</span>
              <span className="property-value">{field.is_unique ? 'Yes' : 'No'}</span>
            </div>
            <div className="property-item">
              <span className="property-label">Custom:</span>
              <span className="property-value">{field.is_custom ? 'Yes' : 'No'}</span>
            </div>
          </div>
        </div>

        {/* Additional Metadata */}
        {(field.help_text || field.default_value || (field.picklist_values && field.picklist_values.length > 0)) && (
          <div className="detail-section">
            <h2 className="section-title">Additional Information</h2>
            
            {field.help_text && (
              <div className="info-block">
                <h3 className="info-title">Help Text</h3>
                <p className="info-content">{field.help_text}</p>
              </div>
            )}
            
            {field.default_value && (
              <div className="info-block">
                <h3 className="info-title">Default Value</h3>
                <p className="info-content">{field.default_value}</p>
              </div>
            )}
            
            {field.picklist_values && field.picklist_values.length > 0 && (
              <div className="info-block">
                <h3 className="info-title">Picklist Values</h3>
                <div className="picklist-values">
                  {Array.isArray(field.picklist_values) 
                    ? typeof field.picklist_values[0] === 'string'
                      ? (field.picklist_values as string[]).map((value, index) => (
                          <span key={index} className="picklist-value">{value}</span>
                        ))
                      : field.picklist_values.map((pv, index) => (
                          <span key={index} className="picklist-value">
                            {typeof pv === 'string' ? pv : (pv.value || pv.label || String(pv))}
                          </span>
                        ))
                    : <span className="picklist-value">{String(field.picklist_values)}</span>
                  }
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default FieldDetailPage;
