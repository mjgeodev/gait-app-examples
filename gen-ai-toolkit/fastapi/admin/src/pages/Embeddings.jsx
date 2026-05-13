import { useState, useRef, useEffect } from 'react';
import StatusMessage from '../components/StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';

const Embeddings = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const pollingIntervalRef = useRef(null);

  const pollTaskStatus = async (taskId) => {
    try {
      const response = await authenticatedFetch(
        getApiUrl(`/embeddings/status/${taskId}`),
        { method: 'GET' }
      );

      if (response.ok) {
        const taskInfo = await response.json();

        // Update status message with current task state
        if (taskInfo.status === 'running') {
          setStatus({
            message: `Processing: ${
              taskInfo.message || 'Updating embeddings...'
            }`,
            type: 'info'
          });
        } else if (taskInfo.status === 'completed') {
          setStatus({
            message: taskInfo.message || 'Embeddings updated successfully',
            type: 'success'
          });
          setIsSubmitting(false);
          if (pollingIntervalRef.current) {
            clearInterval(pollingIntervalRef.current);
            pollingIntervalRef.current = null;
          }
        } else if (taskInfo.status === 'failed') {
          setStatus({
            message: `Failed: ${taskInfo.message || 'Unknown error'}`,
            type: 'error'
          });
          setIsSubmitting(false);
          if (pollingIntervalRef.current) {
            clearInterval(pollingIntervalRef.current);
            pollingIntervalRef.current = null;
          }
        } else if (taskInfo.status === 'pending') {
          setStatus({
            message: 'Task queued, waiting to start...',
            type: 'info'
          });
        }
      } else {
        throw new Error(`Failed to get task status: ${response.status}`);
      }
    } catch (err) {
      console.error('Error polling task status:', err);
      setStatus({
        message: 'Error checking task status. See console for details.',
        type: 'error'
      });
      setIsSubmitting(false);
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    // Clear any existing polling interval
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }

    try {
      const response = await authenticatedFetch(
        getApiUrl('/embeddings', true),
        {
          method: 'PUT'
        }
      );

      if (response.ok) {
        const result = await response.json();
        const taskId = result.task_id;

        setStatus({
          message: result?.message || 'Embedding update task created',
          type: 'info'
        });

        // Start polling for task status
        pollingIntervalRef.current = setInterval(() => {
          pollTaskStatus(taskId);
        }, 2000); // Poll every 2 seconds

        // Do an immediate poll
        pollTaskStatus(taskId);
      } else {
        const errorText = await response.text();
        setStatus({
          message: `Failed to start update: ${response.status}\n${errorText}`,
          type: 'error'
        });
        setIsSubmitting(false);
      }
    } catch (err) {
      setStatus({
        message: 'Error starting update. See console for details.',
        type: 'error'
      });
      console.error(`Error starting update: ${err}`);
      setIsSubmitting(false);
    }
  };

  const clearStatus = () => {
    setStatus({ message: '', type: '' });
    // Clear polling interval when manually clearing status
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, []);

  return (
    <div className="form-page">
      <header className="fel-header">
        <h1>Embeddings Configuration</h1>
      </header>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <div className="submit-status-container">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Updating...' : 'Update Embeddings'}
            </button>
            <StatusMessage
              message={status.message}
              type={status.type}
              onClose={clearStatus}
            />
          </div>
        </form>
      </div>
    </div>
  );
};

export default Embeddings;
