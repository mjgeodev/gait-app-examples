import { useCallback, useEffect, useState } from 'react';
import useAuthenticatedFetch from '../hooks/useAuthenticatedFetch';
import { useApiUrl } from '../hooks/useApiUrl';
import './FormPages.css';
import Table from '../components/Table';
import SkillEditor from '../components/SkillEditor';

const Skills = () => {
  const authenticatedFetch = useAuthenticatedFetch();
  const { getApiUrl } = useApiUrl();

  const [skills, setSkills] = useState([]);
  const [selectedSkill, setSelectedSkill] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const fetchSkills = useCallback(async () => {
    const url = getApiUrl('/skills', true);
    if (!url) return;
    try {
      setIsLoading(true);
      const response = await authenticatedFetch(url);
      if (!response.ok) return;
      const data = await response.json();
      setSkills(data.skills || []);
    } catch (err) {
      console.error('Failed to retrieve skills:', err);
    } finally {
      setIsLoading(false);
    }
  }, [getApiUrl, authenticatedFetch]);

  useEffect(() => {
    fetchSkills();
  }, [fetchSkills]);

  const handleNewSkill = () => {
    setSelectedSkill(null);
    // Small delay to ensure state is cleared before showing editor in new mode
    setTimeout(() => {
      setSelectedSkill({});
    }, 0);
  };

  const handleBack = () => {
    setSelectedSkill(null);
    fetchSkills();
  };

  return (
    <div className="form-page">
      <header className="fel-header">
        <div className="header-with-selector">
          <h1>Skills Configuration</h1>
          {!selectedSkill && (
            <button className="new-skill-button" onClick={handleNewSkill}>
              + New Skill
            </button>
          )}
        </div>
      </header>
      {selectedSkill ? (
        <SkillEditor skill={selectedSkill} onBack={handleBack} onSaved={fetchSkills} />
      ) : isLoading ? (
        <div className="loading-spinner"></div>
      ) : (
        <Table data={skills} onSelectRow={setSelectedSkill} />
      )}
    </div>
  );
};

export default Skills;
