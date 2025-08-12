'use client';

import React, { useState, useEffect } from 'react';
import { createClient } from '@/utils/supabase/client';

const AnalysisStatusPage = () => {
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const supabase = createClient();

  const fetchJobs = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/analysis-jobs');
      if (!response.ok) {
        throw new Error('Failed to fetch analysis jobs');
      }
      const data = await response.json();
      setJobs(data);
    } catch (error) {
      console.error('Error fetching jobs:', error);
      setJobs([]);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchJobs();

    // Set up periodic refresh since we're using API instead of direct Supabase
    const interval = setInterval(fetchJobs, 5000); // Refresh every 5 seconds

    return () => {
      clearInterval(interval);
    };
  }, []);

  if (loading) {
    return <div>Loading...</div>;
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800 border-green-200';
      case 'in_progress': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'failed': return 'bg-red-100 text-red-800 border-red-200';
      case 'pending': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getJobTypeLabel = (jobType: string) => {
    switch (jobType) {
      case 'field_analysis': return 'Field Analysis';
      case 'contextual_analysis': return 'Contextual Analysis';
      case 'batch_analysis': return 'Batch Analysis';
      default: return jobType;
    }
  };

  return (
    <div className="main-content-container">
      <div className="main-content-area">
        <div className="table-header">
          <h1 className="table-title">Analysis Jobs</h1>
          <p className="table-subtitle">Monitor the progress of your field analysis jobs</p>
        </div>

        {jobs.length === 0 ? (
          <div className="empty-state">
            <p>No analysis jobs found. Start analyzing some fields to see jobs here.</p>
          </div>
        ) : (
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Job Info</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Progress</th>
                  <th>Timing</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job) => {
                  const progressPercent = job.total_items > 0 ? (job.processed_items / job.total_items) * 100 : 0;
                  const fieldCount = job.target_fields?.field_ids?.length || job.total_items || 0;
                  
                  return (
                    <tr key={job.id}>
                      <td>
                        <div className="job-info">
                          <div className="job-id">{job.id.substring(0, 8)}...</div>
                          <div className="job-fields">{fieldCount} field{fieldCount !== 1 ? 's' : ''}</div>
                        </div>
                      </td>
                      <td>
                        <span className="job-type-badge">
                          {getJobTypeLabel(job.job_type)}
                        </span>
                      </td>
                      <td>
                        <span className={`status-badge ${getStatusColor(job.status)}`}>
                          {job.status}
                        </span>
                      </td>
                      <td>
                        <div className="progress-container">
                          <div className="progress-bar">
                            <div 
                              className="progress-fill" 
                              style={{ width: `${progressPercent}%` }}
                            ></div>
                          </div>
                          <div className="progress-text">
                            {job.processed_items} / {job.total_items}
                            {job.failed_items > 0 && (
                              <span className="failed-count"> ({job.failed_items} failed)</span>
                            )}
                          </div>
                        </div>
                      </td>
                      <td>
                        <div className="timing-info">
                          <div className="created-time">
                            Created: {new Date(job.created_at).toLocaleString()}
                          </div>
                          {job.started_at && (
                            <div className="started-time">
                              Started: {new Date(job.started_at).toLocaleString()}
                            </div>
                          )}
                          {job.completed_at && (
                            <div className="completed-time">
                              Completed: {new Date(job.completed_at).toLocaleString()}
                            </div>
                          )}
                        </div>
                      </td>
                      <td>
                        {job.error_message && (
                          <div className="error-message">
                            ⚠️ {job.error_message}
                          </div>
                        )}
                        {job.results && (
                          <div className="results-summary">
                            ✅ Analysis complete
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <style jsx>{`
        .empty-state {
          text-align: center;
          padding: 60px 20px;
          color: #666;
          background: white;
          border-radius: 8px;
          border: 1px solid #e0e0e0;
        }

        .job-info {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }

        .job-id {
          font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
          font-size: 12px;
          color: #666;
        }

        .job-fields {
          font-size: 13px;
          color: #333;
        }

        .job-type-badge {
          background: #f0f8ff;
          color: #0066cc;
          padding: 4px 8px;
          border-radius: 4px;
          font-size: 12px;
          font-weight: 500;
        }

        .status-badge {
          padding: 6px 12px;
          border-radius: 6px;
          font-size: 12px;
          font-weight: 500;
          border: 1px solid;
          text-transform: capitalize;
        }

        .progress-container {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }

        .progress-bar {
          width: 100%;
          height: 8px;
          background: #e5e7eb;
          border-radius: 4px;
          overflow: hidden;
        }

        .progress-fill {
          height: 100%;
          background: #3b82f6;
          transition: width 0.3s ease;
        }

        .progress-text {
          font-size: 12px;
          color: #666;
          display: flex;
          align-items: center;
          gap: 4px;
        }

        .failed-count {
          color: #dc2626;
          font-weight: 500;
        }

        .timing-info {
          display: flex;
          flex-direction: column;
          gap: 2px;
          font-size: 11px;
          color: #666;
        }

        .created-time {
          color: #333;
        }

        .started-time {
          color: #0066cc;
        }

        .completed-time {
          color: #16a34a;
        }

        .error-message {
          color: #dc2626;
          font-size: 12px;
          padding: 4px 8px;
          background: #fef2f2;
          border-radius: 4px;
          border: 1px solid #fecaca;
        }

        .results-summary {
          color: #16a34a;
          font-size: 12px;
          padding: 4px 8px;
          background: #f0fdf4;
          border-radius: 4px;
          border: 1px solid #bbf7d0;
        }
      `}</style>
    </div>
  );
};

export default AnalysisStatusPage;