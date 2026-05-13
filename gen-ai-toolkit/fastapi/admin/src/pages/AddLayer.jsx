import { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import esriRequest from '@arcgis/core/request';
import StatusMessage from '../components/StatusMessage';
import PortalSearch from '../components/PortalSearch';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import './FormPages.css';

const AddLayer = () => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [formData, setFormData] = useState({
    url: '',
    max_records: 10000,
    max_values: 50,
    max_samples: 100
  });
  const [availableLayers, setAvailableLayers] = useState([]);
  const [includeLayers, setIncludeLayers] = useState([]);
  const [layerInput, setLayerInput] = useState('');
  const [isFetchingLayers, setIsFetchingLayers] = useState(false);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const pollingIntervalRef = useRef(null);
  const urlDebounceRef = useRef(null);

  // Existing KB layer URIs for duplicate detection
  const [existingLayerUris, setExistingLayerUris] = useState([]);
  const [isMetadataLoaded, setIsMetadataLoaded] = useState(false);

  // Fetch existing KB metadata to detect duplicate service URLs
  useEffect(() => {
    const fetchExistingLayers = async () => {
      const url = getApiUrl('/metadata', true);
      if (!url) {
        setIsMetadataLoaded(true);
        return;
      }
      try {
        const response = await authenticatedFetch(url);
        if (response.ok) {
          const data = await response.json();
          const layers = data.layers?.layers || [];
          const uris = layers.map((l) => l.uri).filter(Boolean);
          setExistingLayerUris(uris);
        }
      } catch {
        // ignore — duplicate detection is best-effort
      } finally {
        setIsMetadataLoaded(true);
      }
    };
    fetchExistingLayers();
  }, [getApiUrl, authenticatedFetch]);

  const selectSearchResult = async (item) => {
    const serviceUrl = item.url;
    if (!serviceUrl) return;

    // Validate the service URL is reachable using ArcGIS IdentityManager credentials
    const normalizedUrl = serviceUrl.replace(/\/$/, '');
    try {
      const response = await esriRequest(normalizedUrl, { query: { f: 'json' } });
      if (response.data?.error) throw new Error(response.data.error.message || 'Service error');
    } catch {
      setStatus({
        message: `Warning: The service URL for "${item.title}" could not be reached. The URL may be inaccessible from this network.`,
        type: 'warning'
      });
    }

    setFormData((prev) => ({ ...prev, url: serviceUrl }));
    setAvailableLayers([]);
    setIncludeLayers([]);
    fetchServiceLayers(serviceUrl);
  };

  // Fetch layer names directly from the Feature/Map Service
  const fetchServiceLayers = useCallback(
    async (url) => {
      if (!url || !url.startsWith('http')) return;
      setIsFetchingLayers(true);
      try {
        const serviceUrl = url.replace(/\/$/, '');
        const response = await esriRequest(serviceUrl, { query: { f: 'json' } });
        const info = response.data;
        if (info.error) throw new Error(info.error.message || 'Service error');
        const allLayers = (info.layers || []).filter((l) => l.name && l.id != null);
        const parentLookup = Object.fromEntries(allLayers.map((l) => [l.id, l]));

        const buildFullName = (layer) => {
          const parts = [layer.name];
          let parentId = layer.parentLayerId;
          while (parentId != null && parentId !== -1 && parentLookup[parentId]) {
            parts.unshift(parentLookup[parentId].name);
            parentId = parentLookup[parentId].parentLayerId;
          }
          return parts.join(' / ');
        };

        const nonGroupLayers = allLayers
          .filter((l) => l.type !== 'Group Layer')
          .map((l) => ({ ...l, fullName: buildFullName(l) }));

        // Determine which layers are already in the KB by comparing URIs
        const existingUriSet = new Set(
          existingLayerUris.map((u) => u.replace(/\/$/, ''))
        );
        const newLayerIds = nonGroupLayers
          .filter((l) => !existingUriSet.has(`${serviceUrl}/${l.id}`))
          .map((l) => l.id);

        setAvailableLayers(nonGroupLayers);

        if (newLayerIds.length === 0 && nonGroupLayers.length > 0) {
          setStatus({
            message: 'All layers from this service are already in the knowledge base.',
            type: 'warning'
          });
          setIncludeLayers([]);
        } else {
          if (newLayerIds.length < nonGroupLayers.length) {
            const existingCount = nonGroupLayers.length - newLayerIds.length;
            setStatus({
              message: `${existingCount} layer(s) already in the knowledge base have been excluded. ${newLayerIds.length} new layer(s) selected.`,
              type: 'info'
            });
          }
          setIncludeLayers(newLayerIds);
        }
      } catch {
        setAvailableLayers([]);
        setIncludeLayers([]);
      } finally {
        setIsFetchingLayers(false);
      }
    },
    [existingLayerUris]
  );

  const pollTaskStatus = async (taskId) => {
    try {
      const response = await authenticatedFetch(
        getApiUrl(`/prepare/status/${taskId}`, true),
        { method: 'GET' }
      );

      if (response.ok) {
        const taskInfo = await response.json();

        if (taskInfo.status === 'running') {
          setStatus({
            message: `Processing: ${taskInfo.message || 'Preparing layer...'}`,
            type: 'info'
          });
        } else if (taskInfo.status === 'completed') {
          setStatus({
            message: taskInfo.message || 'Layer added successfully',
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

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value
    }));

    // When the URL changes, debounce a service-layers lookup
    if (name === 'url') {
      if (urlDebounceRef.current) clearTimeout(urlDebounceRef.current);
      setAvailableLayers([]);
      setIncludeLayers([]);
      urlDebounceRef.current = setTimeout(() => {
        fetchServiceLayers(value.trim());
      }, 800);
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
        getApiUrl('/prepare', true),
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            url: formData.url,
            include_layers: includeLayers,
            exclude_layers: [],
            exclude_patterns: [],
            aliases: [],
            max_records: Number(formData.max_records),
            max_values: Number(formData.max_values),
            max_samples: Number(formData.max_samples),
            title_threshold: 0.8,
            gen_full_kb: true
          })
        }
      );

      if (response.ok) {
        const result = await response.json();
        const taskId = result.task_id;

        setStatus({
          message: result?.message || 'Layer preparation task created',
          type: 'info'
        });

        // Start polling for task status
        pollingIntervalRef.current = setInterval(() => {
          pollTaskStatus(taskId);
        }, 2000);

        // Do an immediate poll
        pollTaskStatus(taskId);
      } else {
        const errorText = await response.text();
        setStatus({
          message: `Failed to start preparation: ${response.status}\n${errorText}`,
          type: 'error'
        });
        setIsSubmitting(false);
      }
    } catch (err) {
      setStatus({
        message: 'Error starting preparation. See console for details.',
        type: 'error'
      });
      console.error(`Error starting preparation: ${err}`);
      setIsSubmitting(false);
    }
  };

  const clearStatus = () => {
    setStatus({ message: '', type: '' });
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
      if (urlDebounceRef.current) {
        clearTimeout(urlDebounceRef.current);
      }
    };
  }, []);

  const layerById = useMemo(
    () => new Map(availableLayers.map((l) => [l.id, l])),
    [availableLayers]
  );

  const addLayer = (id) => {
    if (id === '' || id === null || id === undefined) return;
    const numId = Number(id);
    if (!Number.isInteger(numId) || numId < 0) return;
    if (!includeLayers.includes(numId)) {
      setIncludeLayers((prev) => [...prev, numId]);
    }
    setLayerInput('');
  };

  const removeLayer = (id) => {
    setIncludeLayers((prev) => prev.filter((l) => l !== id));
  };

  const handleLayerInputKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addLayer(layerInput);
    }
  };

  return (
    <div className="form-page">
      <header className="fel-header">
        <h1>Add Layer Configuration</h1>
      </header>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <PortalSearch onSelect={selectSearchResult} disabled={!isMetadataLoaded} />

          <div className="form-group">
            <label htmlFor="urlInput">ArcGIS Feature/Map Service URL:</label>
            <input
              required
              autoComplete="off"
              type="text"
              id="urlInput"
              name="url"
              value={formData.url}
              onChange={handleInputChange}
              disabled={!isMetadataLoaded}
            />
          </div>

          {/* Include Layers multi-select */}
          <div className="form-group">
            <label>
              Include Layers
              {isFetchingLayers && (
                <span className="layer-label-hint layer-label-hint--fetching">
                  (fetching…)
                </span>
              )}
              {!isFetchingLayers && availableLayers.length === 0 && formData.url && (
                <span className="layer-label-hint layer-label-hint--empty">
                  (enter a valid URL to auto-populate)
                </span>
              )}
            </label>

            {/* Chips list */}
            {includeLayers.length > 0 && (
              <div className="layer-chips">
                {includeLayers.map((id) => {
                  const layer = layerById.get(id);
                  const label = layer ? `${layer.fullName} (${id})` : `Layer ${id}`;
                  return (
                    <span key={id} className="layer-chip">
                      {label}
                      <button
                        type="button"
                        className="layer-chip-remove"
                        aria-label={`Remove ${label}`}
                        onClick={() => removeLayer(id)}
                      >
                        ×
                      </button>
                    </span>
                  );
                })}
              </div>
            )}

            {/* Add from available list or free-text */}
            <div className="layer-input-row">
              <select
                value=""
                disabled={availableLayers.length === 0}
                onChange={(e) => {
                  if (e.target.value) addLayer(e.target.value);
                }}
              >
                <option value="">
                  {availableLayers.length > 0
                    ? '— add a layer from service —'
                    : '— no layers available —'}
                </option>
                {availableLayers
                  .filter((l) => !includeLayers.includes(l.id))
                  .map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.fullName} ({l.id})
                    </option>
                  ))}
              </select>
            </div>

            {/* Free-text add */}
            <div className="layer-input-row layer-input-row--freetext">
              <input
                type="number"
                placeholder="Type a layer ID and press Enter or Add"
                value={layerInput}
                onChange={(e) => setLayerInput(e.target.value)}
                onKeyDown={handleLayerInputKeyDown}
              />
              <button
                type="button"
                className="layer-add-btn"
                onClick={() => addLayer(layerInput)}
                disabled={!layerInput.trim()}
              >
                Add
              </button>
            </div>
          </div>

          {/* Numeric parameters */}
          <fieldset>
            <legend>Sampling Parameters</legend>

            <div className="form-group">
              <label htmlFor="max_records">Max Records (per layer)</label>
              <input
                type="number"
                id="max_records"
                name="max_records"
                min="1"
                value={formData.max_records}
                onChange={handleInputChange}
              />
            </div>

            <div className="form-group">
              <label htmlFor="max_values">Max Values (distinct values per field)</label>
              <input
                type="number"
                id="max_values"
                name="max_values"
                min="1"
                value={formData.max_values}
                onChange={handleInputChange}
              />
            </div>

            <div className="form-group">
              <label htmlFor="max_samples">Max Samples (FEL examples to generate)</label>
              <input
                type="number"
                id="max_samples"
                name="max_samples"
                min="1"
                value={formData.max_samples}
                onChange={handleInputChange}
              />
            </div>
          </fieldset>

          <div className="submit-status-container">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Adding...' : 'Add Layer'}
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

export default AddLayer;
