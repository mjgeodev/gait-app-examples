import { useState } from 'react';
import StatusMessage from '../components/StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';
import Viewer from '../components/Viewer';
import { ThumbsDown } from 'lucide-react';

const FelSimulator = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();

  const [formData, setFormData] = useState({
    prompt: ''
  });
  const [responseData, setResponseData] = useState(null);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [feedbackComment, setFeedbackComment] = useState('');
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState(false);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value
    }));
  };

  const handleCommentChange = (e) => {
    setFeedbackComment(e.target.value);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setResponseData(null);
    clearStatus();
    setFeedbackComment('');

    try {
      const response = await authenticatedFetch(
        getApiUrl('/fel', true, { key: 'prompt', value: formData.prompt })
      );

      if (response.ok) {
        const result = await response.json();
        setResponseData(result);
      } else {
        const errorText = await response.text();
        setResponseData(null);
        setStatus({
          message: `Failed to GET FEL: ${response.status}\n${errorText}`,
          type: 'error'
        });
      }
    } catch (err) {
      setResponseData(null);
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

  const handleThumbsDown = async () => {
    setIsSubmittingFeedback(true);

    try {
      const response = await authenticatedFetch(getApiUrl('/feedback', true), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          prompt: formData?.prompt,
          feedback_comment: feedbackComment || '',
          response: responseData
        })
      });

      if (response.ok) {
        const result = await response.json();
        setStatus({
          message: result?.message || 'Feedback submitted',
          type: 'success'
        });
        setFeedbackComment('');
      } else {
        const errorText = await response.text();
        setStatus({
          message: `Failed to submit feedback: ${response.status}\n${errorText}`,
          type: 'error'
        });
      }
    } catch (err) {
      setStatus({
        message: 'Error submitting feedback. See console for details.',
        type: 'error'
      });
      console.error(`Error submitting feedback: ${err}`);
    } finally {
      setIsSubmittingFeedback(false);
    }
  };

  return (
    <div className="form-page">
      <header className="fel-header">
        <h1>FEL Simulator</h1>
      </header>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <div className="form-group">
            <label htmlFor="promptInput">Prompt:</label>
            <input
              required
              autoComplete="off"
              type="text"
              id="promptInput"
              name="prompt"
              value={formData.prompt}
              onChange={handleInputChange}
            />
          </div>

          <div className="submit-status-container">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Waiting...' : 'Submit'}
            </button>
          </div>
        </form>
      </div>
      <Viewer data={responseData} />
      {responseData && (
        <div className="feedback-container">
          <button
            className="thumbs-down-button"
            onClick={handleThumbsDown}
            title="Rate this response as unhelpful"
            disabled={isSubmittingFeedback}
          >
            {isSubmittingFeedback ? (
              'Submitting...'
            ) : (
              <>
                <ThumbsDown size={16} />
                Not helpful
              </>
            )}
          </button>
          <input
            autoComplete="off"
            type="text"
            id="commentInput"
            name="comment"
            value={feedbackComment}
            onChange={handleCommentChange}
            placeholder="Optional comment"
            className="feedback-comment-input"
          />
        </div>
      )}
      <StatusMessage
        message={status.message}
        type={status.type}
        onClose={clearStatus}
      />
    </div>
  );
};

export default FelSimulator;
