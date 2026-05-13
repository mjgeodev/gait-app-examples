import { useState } from 'react';
import StatusMessage from '../components/StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';

const Examples = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const response = await authenticatedFetch(getApiUrl('/examples'), {
        // Need to add knowledgeBase when this endpoint is supported?
        method: 'PUT'
      });

      if (response.ok) {
        const result = await response.json();
        setStatus({
          message: result?.message || 'Updated successfully',
          type: 'success'
        });
      } else {
        const errorText = await response.text();
        setStatus({
          message: `Failed to update: ${response.status}\n${errorText}`,
          type: 'error'
        });
      }
    } catch (err) {
      setStatus({
        message: 'Error updating. See console for details.',
        type: 'error'
      });
      console.error(`Error updating: ${err}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const clearStatus = () => {
    setStatus({ message: '', type: '' });
  };

  return (
    <div className="form-page">
      <header className="fel-header">
        <h1>Examples Configuration</h1>
      </header>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <div className="submit-status-container">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Updating...' : 'Update Examples'}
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

export default Examples;
