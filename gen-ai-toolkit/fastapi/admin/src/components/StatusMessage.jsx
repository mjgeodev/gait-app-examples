import './StatusMessage.css';

const StatusMessage = ({ message, type, onClose }) => {
  if (!message) return null;

  return (
    <div className={`info-box ${type}`} role="status" aria-live="polite">
      <button
        type="button"
        className="info-close"
        aria-label="Close"
        onClick={onClose}
      >
        &times;
      </button>
      <span className="info-message">{message}</span>
    </div>
  );
};

export default StatusMessage;
