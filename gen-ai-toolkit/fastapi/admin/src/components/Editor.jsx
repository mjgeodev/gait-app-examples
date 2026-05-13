import { useEffect, useState, useCallback } from 'react';
import {
  Check,
  CirclePlus,
  CircleX,
  Pencil,
  Trash,
  Undo,
  Redo,
  RotateCcw
} from 'lucide-react';
import { JsonEditor, githubDarkTheme } from 'json-edit-react';
import useUndo from 'use-undo';
import StatusMessage from './StatusMessage';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import '../pages/FormPages.css';

/**
 * Metadata Editor Component
 *
 * A React component that provides a visual JSON editor interface for metadata configuration.
 *
 * Props:
 * @param {string} fetchEndpoint - API endpoint to fetch initial data
 */
const Editor = ({ fetchEndpoint, title }) => {
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();
  const [initialData, setInitialData] = useState({});
  const [status, setStatus] = useState({ message: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [fetchError, setFetchError] = useState(null);

  // Default properties for new entities in metadata schema
  const defaultSchemas = {
    layer: {
      name: '',
      alias: '',
      stype: '',
      display: '',
      subtype: '',
      columns: [],
      hints: [],
      uri: ''
    },
    column: {
      name: '',
      alias: '',
      dtype: '',
      minmax: [],
      utype: '',
      keyval: {},
      hints: [],
      values: []
    },
    fel0: {
      text: '',
      layer1: '',
      layer2: ''
    },
    fel1: {
      text: '',
      layer: '',
      where: ''
    },
    fel2: {
      text: '',
      layer1: '',
      where1: '',
      layer2: '',
      where2: '',
      relation: '',
      distance: 0,
      unit: ''
    },
    routes: {
      name: '',
      utterances: [],
      description: '',
      score_threshold: 0.5
    }
  };

  // Provide default values based on the path/context
  const getDefaultValue = ({ key, path }) => {
    const pathString = path.join('.');

    // Default layer
    if (pathString === 'layers' || pathString.endsWith('.layers')) {
      return defaultSchemas.layer;
    }

    // Default Column
    if (
      pathString.includes('columns') &&
      (pathString.endsWith('columns') || key === 'columns')
    ) {
      return defaultSchemas.column;
    }

    // Default hints, values, and utterances
    if (
      pathString.includes('hints') ||
      pathString.includes('values') ||
      pathString.includes('utterances')
    ) {
      return '';
    }

    // Default values for minmax array children
    if (pathString.includes('minmax')) {
      return 0;
    }

    // Default values
    if (pathString.includes('keyval')) {
      return '';
    }

    // Default fel
    if (key === 'fel0') {
      return defaultSchemas.fel0;
    }
    if (key === 'fel1') {
      return defaultSchemas.fel1;
    }
    if (key === 'fel2') {
      return defaultSchemas.fel2;
    }

    // Default route
    if (key === 'routes') {
      return defaultSchemas.routes;
    }

    // Default behavior - return undefined to let the editor handle it
    return undefined;
  };

  // Use the use-undo hook for metadata state management with static initial value
  const [
    dataState,
    {
      set: setData,
      reset: resetData,
      undo: undoData,
      redo: redoData,
      canUndo,
      canRedo
    }
  ] = useUndo({});

  const data = dataState.present;

  // Helper function to convert null values to empty strings recursively
  const convertNullToEmptyString = (obj) => {
    if (obj === null) return '';
    if (typeof obj !== 'object') return obj;
    if (Array.isArray(obj)) {
      return obj.map(convertNullToEmptyString);
    }
    const result = {};
    for (const key in obj) {
      result[key] = convertNullToEmptyString(obj[key]);
    }
    return result;
  };

  const fetchData = useCallback(async () => {
    const url = getApiUrl(fetchEndpoint, true);
    if (!url) return; // KB not selected yet

    setIsLoading(true);
    setFetchError(null);

    try {
      const response = await authenticatedFetch(url);
      if (response.ok) {
        const data = await response.json();
        const dataValue = convertNullToEmptyString(data || {});

        // Set initial metadata and reset the undo state to this baseline
        setInitialData(dataValue);
        resetData(dataValue);
      } else {
        const errorMsg = `Failed to fetch data: ${response.status}`;
        console.error(`Failed to fetch ${fetchEndpoint}: ${response.status}`);
        setFetchError(errorMsg);
        // Clear data on error
        setInitialData({});
        resetData({});
      }
    } catch (err) {
      const errorMsg = `Network error: ${err.message}`;
      console.error(`Error retrieving ${fetchEndpoint}: ${err}`);
      setFetchError(errorMsg);
      // Clear data on error
      setInitialData({});
      resetData({});
    } finally {
      setIsLoading(false);
    }
  }, [fetchEndpoint, getApiUrl, authenticatedFetch, resetData]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Keyboard shortcuts for undo/redo
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.ctrlKey || event.metaKey) {
        if (event.key === 'z' && !event.shiftKey) {
          event.preventDefault();
          if (canUndo) {
            undoData();
          }
        } else if (event.key === 'y' || (event.key === 'z' && event.shiftKey)) {
          event.preventDefault();
          if (canRedo) {
            redoData();
          }
        }
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [canUndo, canRedo, undoData, redoData]);

  const handleReset = () => {
    // Create a fresh deep copy of initial metadata to avoid circular references
    const freshInitialData = JSON.parse(JSON.stringify(initialData));
    resetData(freshInitialData);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const response = await authenticatedFetch(getApiUrl(fetchEndpoint, true), {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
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

  const defineEditRestrictions = ({ key, level, parentData, value }) => {
    // Prevent editing the root metadata object
    if (level === 0) return true;

    // Prevent editing all non-primitive elements
    return typeof parentData[key] === 'object';
  };

  const restrictChange = ({ newValue, name }) => {
    // Restrict score_threshold between 0.0 and 1.0 with up to two decimal places
    if (name === 'score_threshold') {
      const numValue = parseFloat(newValue);
      // Check if it's a valid number
      if (isNaN(numValue)) {
        return 0.5;
      }

      if (numValue < 0) {
        return 0.0;
      }

      if (numValue > 1) {
        return 1.0;
      }

      // Check if it has at most 2 decimal places
      const decimalPlaces = (newValue.toString().split('.')[1] || '').length;
      if (decimalPlaces > 2) {
        return Math.floor(numValue * 100) / 100;
      }
      return newValue;
    }
    return newValue;
  };

  const defineAddRestrictions = ({ level, key, parentData }) => {
    // Prevent adding keys to the root metadata object
    if (level === 0) return true;

    // Allow adding keys to keyval objects
    if (key === 'keyval') return false;

    // Restrict minmax array to max 2 elements
    if (key === 'minmax' && parentData[key] && parentData[key].length >= 2) {
      return true;
    }

    const isLayer =
      typeof parentData[key] === 'object' && Array.isArray(parentData[key]);

    // Prevent adding keys to any non-array entity
    return !isLayer;
  };

  const defineDeleteRestrictions = ({ level, parentData, size, key, path }) => {
    // Prevent deleting the root metadata object
    if (level === 0) return true;

    // Allow deleting keys within keyval objects by checking the path
    const pathString = path?.join('.') || '';
    if (
      pathString.includes('.keyval') ||
      (parentData && 'keyval' in parentData && key === 'keyval')
    ) {
      // If we're inside keyval or at keyval's children, allow deletion of children but not keyval itself
      return key === 'keyval';
    }

    const parentIsLayer =
      typeof parentData === 'object' && Array.isArray(parentData);

    // Prevent deleting keys from any non-array entity
    return !parentIsLayer;
  };

  const truncateText = (text, maxLength = 100) => {
    if (text === null || text === undefined) return '';
    const str = String(text);
    return str.length > maxLength
      ? str.substring(0, maxLength) + '...'
      : str;
  };

  const defineCustomLabel = ({ parentData, value, key }) => {
    const isLayer =
      typeof parentData?.[key] === 'object' && Array.isArray(parentData[key]);

    if (isLayer) {
      return `count: ${value.length}`;
    }

    const parentIsLayer =
      typeof parentData === 'object' && Array.isArray(parentData);

    if (parentIsLayer) {
      if (value == null) return 'null';
      if (typeof value !== 'object') return truncateText(value);
      return truncateText(value?.name || value?.text);
    }
  };

  return (
    <div className="form-page">
      <div className="metadata-editor">
        <div className="editor-controls">
          <div className="reset-controls">
            <button
              type="button"
              disabled={!canUndo || isLoading || fetchError}
              onClick={handleReset}
              className="control-button reset-button"
              title="Reset to initial state"
            >
              <RotateCcw size={16} />
              Reset
            </button>
          </div>
          <div className="undo-redo-controls">
            <button
              type="button"
              onClick={undoData}
              disabled={!canUndo || isLoading || fetchError}
              className="control-button"
              title={`Undo (Ctrl+Z) - ${dataState.past.length} actions available`}
            >
              <Undo size={16} />
              Undo
            </button>
            <button
              type="button"
              onClick={redoData}
              disabled={!canRedo || isLoading || fetchError}
              className="control-button"
              title={`Redo (Ctrl+Y) - ${dataState.future.length} actions available`}
            >
              <Redo size={16} />
              Redo
            </button>
          </div>
        </div>

        {isLoading ? (
          <div className="editor-loading">
            <p>Loading data...</p>
          </div>
        ) : fetchError ? (
          <div className="editor-error">
            <p>Error loading data: {fetchError}</p>
            <button
              onClick={fetchData}
              className="control-button"
              type="button"
            >
              Retry
            </button>
          </div>
        ) : (
          <JsonEditor
            data={data}
            setData={setData}
            enableClipboard={false}
            restrictDrag
            theme={githubDarkTheme}
            defaultValue={getDefaultValue}
            restrictEdit={defineEditRestrictions}
            restrictAdd={defineAddRestrictions}
            restrictDelete={defineDeleteRestrictions}
            onChange={restrictChange}
            icons={{
              add: <CirclePlus color="#90EE90" />,
              edit: <Pencil />,
              delete: <Trash color="#8B0000" />,
              ok: <Check color="#90EE90" />,
              cancel: <CircleX color="#8B0000" />
            }}
            indent={3}
            rootName={''}
            collapseClickZones={['header']}
            collapse={2}
            restrictTypeSelection
            maxWidth={'100%'}
            customText={{
              ITEMS_MULTIPLE: defineCustomLabel,
              ITEM_SINGLE: defineCustomLabel
            }}
          />
        )}
      </div>

      <div className="form-main">
        <form onSubmit={handleSubmit} className="form-container">
          <div className="submit-status-container">
            <button
              type="submit"
              disabled={isSubmitting || isLoading || fetchError}
            >
              {isSubmitting ? 'Updating...' : `Update ${title}`}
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

export default Editor;
