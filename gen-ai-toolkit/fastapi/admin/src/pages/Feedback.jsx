import { useEffect, useState, useCallback, useMemo } from 'react';
import useApiUrl from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import StatusMessage from '../components/StatusMessage';
import Viewer from '../components/Viewer';
import './FormPages.css';
import {
  ArrowDownNarrowWide,
  ArrowUpNarrowWide,
  X,
  ChevronDown,
  ChevronRight
} from 'lucide-react';

const Feedback = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [feedbackData, setFeedbackData] = useState([]);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isLoading, setIsLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [sortField, setSortField] = useState(null);
  const [sortDirection, setSortDirection] = useState(null);
  const [expandedRows, setExpandedRows] = useState(new Set());

  const fetchFeedback = useCallback(async () => {
    const url = getApiUrl('/feedback', true);
    if (!url) return; // KB not selected yet

    try {
      setIsLoading(true);
      const response = await authenticatedFetch(url);
      if (response.ok) {
        const data = await response.json();
        setFeedbackData(data.feedbacks || []);
      } else {
        console.error(`Failed to fetch feedback: ${response.status}`);
        setStatus({
          message: `Failed to fetch feedback: ${response.status}`,
          type: 'error'
        });
      }
    } catch (err) {
      console.error(`Error retrieving feedback: ${err}`);
      setStatus({
        message: 'Error retrieving feedback. See console for details.',
        type: 'error'
      });
    } finally {
      setIsLoading(false);
    }
  }, [getApiUrl, authenticatedFetch]);

  const deleteFeedback = async (feedbackId) => {
    if (
      !window.confirm('Are you sure you want to delete this feedback record?')
    ) {
      return;
    }

    try {
      setDeletingId(feedbackId);
      const response = await authenticatedFetch(
        getApiUrl(`/feedback/${feedbackId}`),
        {
          method: 'DELETE'
        }
      );

      if (response.ok) {
        setStatus({
          message: 'Feedback deleted successfully',
          type: 'success'
        });
        // Refresh the feedback list
        await fetchFeedback();
      } else {
        const errorText = await response.text();
        setStatus({
          message: `Failed to delete feedback: ${response.status}\n${errorText}`,
          type: 'error'
        });
      }
    } catch (err) {
      console.error(`Error deleting feedback: ${err}`);
      setStatus({
        message: 'Error deleting feedback. See console for details.',
        type: 'error'
      });
    } finally {
      setDeletingId(null);
    }
  };

  const handleSort = (field) => {
    if (sortField === field && sortDirection === 'desc') {
      setSortField(null);
      setSortDirection(null);
      return;
    } else if (sortField === field) {
      setSortDirection('desc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  const toggleRowExpansion = (feedbackId) => {
    setExpandedRows((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(feedbackId)) {
        newSet.delete(feedbackId);
      } else {
        newSet.add(feedbackId);
      }
      return newSet;
    });
  };

  const sortedFeedback = useMemo(() => {
    if (!sortField || !sortDirection) {
      return feedbackData;
    }

    return [...feedbackData].sort((a, b) => {
      let aValue = a[sortField];
      let bValue = b[sortField];

      // Handle null/undefined values
      if (aValue == null && bValue == null) return 0;
      if (aValue == null) return sortDirection === 'asc' ? 1 : -1;
      if (bValue == null) return sortDirection === 'asc' ? -1 : 1;

      // Convert to strings for comparison if not already
      if (typeof aValue === 'string') {
        aValue = aValue.toLowerCase();
      }
      if (typeof bValue === 'string') {
        bValue = bValue.toLowerCase();
      }

      // Handle date fields
      if (sortField === 'feedback_dt') {
        aValue = new Date(aValue);
        bValue = new Date(bValue);
      }

      let comparison = 0;
      if (aValue < bValue) {
        comparison = -1;
      } else if (aValue > bValue) {
        comparison = 1;
      }

      return sortDirection === 'asc' ? comparison : -comparison;
    });
  }, [feedbackData, sortField, sortDirection]);

  const renderSortArrow = (field) => {
    if (field === sortField) {
      return sortDirection === 'desc' ? (
        <ArrowDownNarrowWide size="18" />
      ) : (
        <ArrowUpNarrowWide size="18" />
      );
    }
  };

  const clearStatus = () => {
    setStatus({ message: '', type: '' });
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return dateString;
    }
  };

  const truncateText = (text, maxLength = 100) => {
    if (!text) return 'N/A';
    return text.length > maxLength
      ? text.substring(0, maxLength) + '...'
      : text;
  };

  useEffect(() => {
    fetchFeedback();
  }, [fetchFeedback]);

  return (
    <div className="form-page">
      <header className="fel-header">
        <h1>Feedback Management</h1>
      </header>

      <div className="form-main">
        <div className="form-container">
          <StatusMessage
            message={status.message}
            type={status.type}
            onClose={clearStatus}
          />

          {isLoading ? (
            <div className="editor-loading">
              <p>Loading feedback records...</p>
            </div>
          ) : feedbackData.length === 0 ? (
            <div className="editor-loading">
              <p>No feedback records found</p>
            </div>
          ) : (
            <div className="feedback-table-container">
              <table className="feedback-table">
                <thead>
                  <tr>
                    <th></th>
                    <th onClick={() => handleSort('feedback_dt')}>
                      <div>Date {renderSortArrow('feedback_dt')}</div>
                    </th>
                    <th onClick={() => handleSort('prompt')}>
                      <div>Prompt {renderSortArrow('prompt')}</div>
                    </th>
                    <th onClick={() => handleSort('feedback_comment')}>
                      <div>
                        Comment
                        {renderSortArrow('feedback_comment')}
                      </div>
                    </th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {sortedFeedback.map((feedback) => (
                    <>
                      <tr key={feedback.feedback_id}>
                        <td>
                          <button
                            className="expand-button"
                            onClick={() =>
                              toggleRowExpansion(feedback.feedback_id)
                            }
                            title={
                              expandedRows.has(feedback.feedback_id)
                                ? 'Hide response'
                                : 'View response'
                            }
                            aria-label={
                              expandedRows.has(feedback.feedback_id)
                                ? 'Hide response'
                                : 'View response'
                            }
                          >
                            {expandedRows.has(feedback.feedback_id) ? (
                              <ChevronDown size="16" />
                            ) : (
                              <ChevronRight size="16" />
                            )}
                          </button>
                        </td>
                        <td>{formatDate(feedback.feedback_dt)}</td>
                        <td title={feedback.prompt}>
                          {truncateText(feedback.prompt)}
                        </td>
                        <td title={feedback.feedback_comment}>
                          {truncateText(feedback.feedback_comment)}
                        </td>
                        <td>
                          <button
                            className="delete-button"
                            onClick={() => deleteFeedback(feedback.feedback_id)}
                            disabled={deletingId === feedback.feedback_id}
                            title="Delete feedback record"
                            aria-label="Delete feedback record"
                          >
                            {deletingId === feedback.feedback_id ? (
                              '...'
                            ) : (
                              <X size="16" />
                            )}
                          </button>
                        </td>
                      </tr>
                      {expandedRows.has(feedback.feedback_id) && (
                        <tr
                          key={`${feedback.feedback_id}-expanded`}
                          className="expanded-row"
                        >
                          <td colSpan="5">
                            <div className="response-viewer-container">
                              <h3>Response</h3>
                              {feedback.response ? (
                                <Viewer data={feedback.response} />
                              ) : (
                                <p className="no-response">
                                  No response available
                                </p>
                              )}
                            </div>
                          </td>
                        </tr>
                      )}
                    </>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Feedback;
