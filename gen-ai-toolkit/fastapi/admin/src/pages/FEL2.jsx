import { useState, useEffect, useCallback } from 'react';
import StatusMessage from '../components/StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';

const FEL2 = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [formData, setFormData] = useState({
    text: '',
    layer1: '',
    where1: '',
    layer2: '',
    where2: '',
    relation: 'intersects',
    distance: 0,
    unit: 'meters'
  });
  const [layers, setLayers] = useState([]);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showDistanceFields, setShowDistanceFields] = useState(false);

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

  useEffect(() => {
    setShowDistanceFields(formData.relation === 'withinDistance');
  }, [formData.relation]);

  const handleInputChange = (e) => {
    const { name, value, type } = e.target;
    let processedValue = value;

    if (type === 'number') {
      processedValue = Number(value);
    }

    setFormData((prev) => ({
      ...prev,
      [name]: processedValue
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const submitData = { ...formData };
      if (!showDistanceFields) {
        submitData.distance = 0;
      }

      const response = await authenticatedFetch(getApiUrl('/fel2', true), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(submitData)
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
        <h1>FEL 2 Configuration</h1>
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

          <fieldset>
            <legend>Layer 1</legend>
            <div className="form-group">
              <label htmlFor="layer1Input">Name:</label>
              <select
                required
                id="layer1Input"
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
              <label htmlFor="whereInput1">Where:</label>
              <input
                autoComplete="off"
                type="text"
                id="whereInput1"
                name="where1"
                value={formData.where1}
                onChange={handleInputChange}
              />
            </div>
          </fieldset>

          <fieldset>
            <legend>Layer 2</legend>
            <div className="form-group">
              <label htmlFor="layer2Input">Name:</label>
              <select
                required
                id="layer2Input"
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

            <div className="form-group">
              <label htmlFor="whereInput2">Where:</label>
              <input
                autoComplete="off"
                type="text"
                id="whereInput2"
                name="where2"
                value={formData.where2}
                onChange={handleInputChange}
              />
            </div>
          </fieldset>

          <div className="form-group">
            <label htmlFor="relationInput">Relation:</label>
            <select
              required
              id="relationInput"
              name="relation"
              value={formData.relation}
              onChange={handleInputChange}
            >
              <option value="intersects">Intersects</option>
              <option value="contains">Contains</option>
              <option value="within">Within</option>
              <option value="withinDistance">Within Distance</option>
            </select>
          </div>

          {showDistanceFields && (
            <>
              <div className="form-group">
                <label htmlFor="distanceInput">Distance:</label>
                <input
                  required
                  autoComplete="off"
                  type="number"
                  id="distanceInput"
                  name="distance"
                  min="0"
                  step="any"
                  value={formData.distance}
                  onChange={handleInputChange}
                />
              </div>

              <div className="form-group">
                <label htmlFor="unitInput">Unit:</label>
                <select
                  required
                  id="unitInput"
                  name="unit"
                  value={formData.unit}
                  onChange={handleInputChange}
                >
                  <option value="meters">Meters</option>
                  <option value="kilometers">Kilometers</option>
                  <option value="miles">Miles</option>
                  <option value="feet">Feet</option>
                </select>
              </div>
            </>
          )}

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

export default FEL2;
