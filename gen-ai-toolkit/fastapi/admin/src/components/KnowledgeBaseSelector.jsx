import { useCallback, useContext, useEffect, useState } from 'react';
import { useApiUrl } from '../hooks/useApiUrl';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import MetaContext from '../contexts/MetaContext';

const KnowledgeBaseSelector = () => {
  const { knowledgeBase, setKnowledgeBase } = useContext(MetaContext);
  const [knowledgeBaseOptions, setKnowledgeBaseOptions] = useState([]);
  const { getApiUrl } = useApiUrl();
  const authenticatedFetch = useAuthenticatedFetch();

  const fetchKnowledgeBaseOptions = useCallback(async () => {
      try {
        const response = await authenticatedFetch(getApiUrl('/kbase'));
        const kbList = await response.json();

        if (Array.isArray(kbList)) {
          setKnowledgeBaseOptions(kbList);
          // Set the first option as default if no knowledge base is currently selected
          if (!knowledgeBase && kbList.length > 0) {
            setKnowledgeBase(kbList[0].kb_name);
          }
        }
      } catch (err) {
        console.error(err);
      }
    }, [getApiUrl, authenticatedFetch, knowledgeBase, setKnowledgeBase]);

  useEffect(() => {
    fetchKnowledgeBaseOptions();
  }, [fetchKnowledgeBaseOptions]);

  const handleKnowledgeBaseChange = (e) => {
    setKnowledgeBase(e.target.value);
  };

  return (
    <select
      id="kbSelect"
      value={knowledgeBase}
      onChange={handleKnowledgeBaseChange}
      className="header-kb-selector"
    >
      <option value="">-- Select Knowledge Base --</option>
      {knowledgeBaseOptions.map((kb) => (
        <option key={kb.kb_name} value={kb.kb_name}>
          {kb.kb_name}
        </option>
      ))}
    </select>
  );
};

export default KnowledgeBaseSelector;
