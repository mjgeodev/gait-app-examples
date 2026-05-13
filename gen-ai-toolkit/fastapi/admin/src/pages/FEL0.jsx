import { useState, useEffect, useCallback } from 'react';
import StatusMessage from '../components/StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';

const FEL0 = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [formData, setFormData] = useState({
    text: '',
    layer1: '',
    layer2: ''
  });
  const [layers, setLayers] = useState([]);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchLayers = useCallback(async () => {
    const url = getApiUrl('/metadata', true);
    if (!url) return; // KB not selected yet

    try {
      const response = await authenticatedFetch(url);
      if (response.ok) {
        const data = await response.json();
        setLayers((data.layers || []).map(l => l.name));
      } else {
        console.error(`Failed to fetch layers: ${response.status}`);
      }
    } catch (err) {
      console.error(`Error retrieving FEL Layers: ${err}`);
    }
  }, [getApiUrl, authenticatedFetch]);

  useEffect(() => {
    fetchLayers();
  }, [fetchLayers]);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const response = await authenticatedFetch(getApiUrl('/fel0', true), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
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
        <h1>FEL 0 Configuration</h1>
      </header>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <div className="form-group">
            <label htmlFor="textInput">Text:</label>
            <input
              required
              autoComplete="off"
              type="text"
              id="textInput"
              name="text"
              value={formData.text}
              onChange={handleInputChange}
            />
          </div>

          <div className="form-group">
            <label htmlFor="layer1">Layer 1:</label>
            <select
              required
              id="layer1"
              name="layer1"
              value={formData.layer1}
              onChange={handleInputChange}
            >
              <option value="">Select a layer</option>
              {layers.map((layer) => (
                <option key={layer} value={layer}>
                  {layer}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="layer2">Layer 2:</label>
            <select
              id="layer2"
              name="layer2"
              value={formData.layer2}
              onChange={handleInputChange}
            >
              <option value="">None</option>
              {layers.map((layer) => (
                <option key={layer} value={layer}>
                  {layer}
                </option>
              ))}
            </select>
          </div>

          {/* <details>
            <summary>Advanced</summary>
            <div className="form-collapsible">
              <label htmlFor="layersPathInput">Layers Path:</label>
              <input
                autoComplete="off"
                type="text"
                id="layersPathInput"
                name="layers_json"
                value={formData.layers_json}
                onChange={handleInputChange}
              />
            </div>
          </details> */}

          <div className="submit-status-container">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Saving...' : 'Save Configuration'}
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

export default FEL0;
