import { useEffect, useMemo, useState } from 'react';
import useAuthenticatedFetch from '../hooks/useAuthenticatedFetch';
import { useApiUrl } from '../hooks/useApiUrl';
import skillTemplate from '../assets/skill-template.md?raw';
import StatusMessage from './StatusMessage';
import './SkillEditor.css';
import {
  ChevronLeft
} from 'lucide-react';

/**
 * Coerce a string value back to its likely JSON type.
 * Returns booleans, null, numbers, or the original string.
 */
function coerceValue(str) {
  const trimmed = str.trim();
  if (trimmed === 'true') return true;
  if (trimmed === 'false') return false;
  if (trimmed === 'null') return null;
  if (trimmed !== '' && !isNaN(trimmed) && !isNaN(parseFloat(trimmed))) return Number(trimmed);
  return str;
}

const SkillEditor = ({ skill, onBack, onSaved }) => {
  const authenticatedFetch = useAuthenticatedFetch();
  const { getApiUrl } = useApiUrl();
  const [isLoading, setIsLoading] = useState(false);
  const [status, setStatus] = useState({ message: '', type: '' });
  const [keyValuePairs, setKeyValuePairs] = useState([
    { key: 'name', value: '', required: true },
    { key: 'description', value: '', required: true }
  ]);
  const [markdownContent, setMarkdownContent] = useState(skillTemplate);
  const [initialSnapshot, setInitialSnapshot] = useState(null);

  const isNewSkill = useMemo(() => !skill || !skill.name, [skill]);

  // Fetch full skill data if in view/edit mode
  useEffect(() => {
    if (skill && skill.name) {
      fetchFullSkill(skill.name);
    }
  }, [skill]);

  const fetchFullSkill = async (skillName) => {
    const url = getApiUrl(`/skills/${encodeURIComponent(skillName)}`, true);
    if (!url) return;
    try {
      setIsLoading(true);
      const response = await authenticatedFetch(url);
      if (!response.ok) {
        setStatus({ message: `Failed to load skill: ${response.statusText}`, type: 'error' });
        return;
      }
      const data = await response.json();
      const pairs = Object.entries(data.frontmatter || {}).map(([key, value]) => ({
        key,
        value: String(value),
        originalValue: value,
        required: key === 'name' || key === 'description'
      }));
      // Ensure name and description are always present
      if (!pairs.find(p => p.key === 'name')) {
        pairs.unshift({ key: 'name', value: data.name || skillName, originalValue: data.name || skillName, required: true });
      }
      if (!pairs.find(p => p.key === 'description')) {
        const nameIdx = pairs.findIndex(p => p.key === 'name');
        pairs.splice(nameIdx + 1, 0, { key: 'description', value: '', originalValue: '', required: true });
      }
      setKeyValuePairs(pairs);
      setMarkdownContent(data.body || '');

      const snapshot = JSON.stringify({
        pairs: pairs.map(p => ({ key: p.key, value: p.value })),
        body: data.body || '',
      });
      setInitialSnapshot(snapshot);
    } catch (_err) {
      setStatus({ message: 'Failed to fetch skill.', type: 'error' });
    } finally {
      setIsLoading(false);
    }
  };

  const hasEditsPending = useMemo(() => {
    if (isNewSkill) {
      // For new skills: hasEditsPending if anything was typed
      return keyValuePairs.some(p => p.value.trim() !== '') ||
            markdownContent !== skillTemplate;
    }
    if (!initialSnapshot) return false;
    const current = JSON.stringify({
      pairs: keyValuePairs.map(p => ({ key: p.key, value: p.value })),
      body: markdownContent,
    });
    return current !== initialSnapshot;
  }, [keyValuePairs, markdownContent, initialSnapshot, isNewSkill]);

  const handleAddKeyValue = () => {
    setKeyValuePairs([...keyValuePairs, { key: '', value: '', required: false }]);
  };

  const handleRemoveKeyValue = (index) => {
    const pair = keyValuePairs[index];
    if (pair.required) return;
    
    const updatedPairs = keyValuePairs.filter((_, i) => i !== index);
    setKeyValuePairs(updatedPairs);
  };

  const handleKeyChange = (index, newKey) => {
    const updatedPairs = [...keyValuePairs];
    updatedPairs[index].key = newKey;
    setKeyValuePairs(updatedPairs);
  };

  const handleValueChange = (index, newValue) => {
    const updatedPairs = [...keyValuePairs];
    updatedPairs[index].value = newValue;
    setKeyValuePairs(updatedPairs);
  };

  const handleMarkdownChange = (e) => {
    setMarkdownContent(e.target.value);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ message: '', type: '' });

    // For new skills, use the frontmatter name; for existing skills, use
    // the original folder name from the selected row so renaming the
    // frontmatter name field doesn't PUT to a different path.
    const skillName = isNewSkill
      ? keyValuePairs.find(p => p.key === 'name')?.value?.trim()
      : skill.name;

    if (!skillName) {
      setStatus({ message: 'Skill name is required.', type: 'error' });
      return;
    }

    // Build frontmatter object from key-value pairs, preserving
    // original JSON types when the display string was not changed.
    const frontmatter = {};
    keyValuePairs
      .filter(pair => pair.key.trim())
      .forEach(pair => {
        const k = pair.key.trim();
        // If the string representation hasn't changed, use the original typed value
        if (pair.originalValue !== undefined && String(pair.originalValue) === pair.value) {
          frontmatter[k] = pair.originalValue;
        } else {
          frontmatter[k] = coerceValue(pair.value);
        }
      });

    const url = getApiUrl(`/skills/${encodeURIComponent(skillName)}`, true);
    if (!url) {
      setStatus({ message: 'No knowledge base selected.', type: 'error' });
      return;
    }

    try {
      const response = await authenticatedFetch(url, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ frontmatter, body: markdownContent }),
      });

      if (response.ok) {
        setStatus({ message: `Skill '${skillName}' saved.`, type: 'success' });
        if (onSaved) onSaved();
      } else {
        const err = await response.json().catch(() => ({}));
        setStatus({ message: err.detail || 'Failed to save skill.', type: 'error' });
      }
    } catch (_err) {
      setStatus({ message: 'Network error saving skill.', type: 'error' });
    }
  };

  const handleBack = () => {
    if (hasEditsPending && !window.confirm('You have unsaved changes on this skill. Discard and return to skills list?')) return;
    onBack();
  };

  if (isLoading) {
    return <div className="loading-spinner"></div>;
  }

  return (
    <div className="skill-editor">
      <div className="editor-header">
        <button type="button" className="back-button" onClick={handleBack} aria-label="Back to skills list">
          <ChevronLeft />
        </button>
        <h2>{isNewSkill ? 'Create New Skill' : `Edit: ${skill.name}`}</h2>
      </div>

      <StatusMessage
        message={status.message}
        type={status.type}
        onClose={() => setStatus({ message: '', type: '' })}
      />
      
      <form onSubmit={handleSubmit}>
        <section className="metadata-section">
          <h3>Metadata</h3>
          <div className="key-value-pairs">
            {keyValuePairs.map((pair, index) => (
              <div key={pair.key || `pair-${index}`} className="key-value-pair">
                <input
                  type="text"
                  className="key-input"
                  value={pair.key}
                  onChange={(e) => handleKeyChange(index, e.target.value)}
                  placeholder="Key"
                  disabled={pair.required}
                  required={pair.required}
                />
                <input
                  type="text"
                  className="value-input"
                  value={pair.value}
                  onChange={(e) => handleValueChange(index, e.target.value)}
                  placeholder="Value"
                  required={pair.required || pair.key.trim() !== ''}
                />
                {!pair.required && (
                  <button
                    type="button"
                    className="remove-button"
                    onClick={() => handleRemoveKeyValue(index)}
                    aria-label={`Remove field ${pair.key || 'unnamed'}`}
                  >
                    ✕
                  </button>
                )}
              </div>
            ))}
          </div>
          <button type="button" className="add-button" onClick={handleAddKeyValue}>
            + Add Field
          </button>
        </section>

        <section className="markdown-section">
          <h3>Content</h3>
          <textarea
            className="markdown-textarea"
            value={markdownContent}
            onChange={handleMarkdownChange}
            placeholder="Enter markdown content..."
            rows={20}
          />
        </section>

        <button type="submit" className="save-button" disabled={!hasEditsPending}>
          {isNewSkill ? 'Create Skill' : 'Save Changes'}
        </button>
      </form>
    </div>
  );
};

export default SkillEditor;