import { useState, useRef, useCallback, useEffect } from 'react';
import { useAuth } from '../hooks/useAuth';
import { Search, CircleCheck } from 'lucide-react';

const SEARCHABLE_TYPES = [
  'Feature Service',
  'Map Service'
];

const PortalSearch = ({ onSelect, disabled = false }) => {
  const { user } = useAuth();
  const [searchTerm, setSearchTerm] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const searchDebounceRef = useRef(null);
  const searchAbortRef = useRef(null);

  const portal = user?.portal || null;

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (searchDebounceRef.current) clearTimeout(searchDebounceRef.current);
      if (searchAbortRef.current) searchAbortRef.current.abort();
    };
  }, []);

  const searchPortal = useCallback(
    async (term) => {
      if (!term.trim() || !portal) return;
      // Abort any in-flight search
      if (searchAbortRef.current) searchAbortRef.current.abort();
      const controller = new AbortController();
      searchAbortRef.current = controller;
      setIsSearching(true);
      try {
        const typeFilter = SEARCHABLE_TYPES.map((t) => `type:"${t}"`).join(' OR ');
        const { results } = await portal.queryItems(
          {
            query: `(${term}) (${typeFilter})`,
            num: 60,
          },
          { signal: controller.signal }
        );
        results.sort((a, b) => {
          const aAuth = (a.sourceJSON?.contentStatus || '').includes('authoritative') ? 0 : 1;
          const bAuth = (b.sourceJSON?.contentStatus || '').includes('authoritative') ? 0 : 1;
          return aAuth - bAuth;
        });
        setSearchResults(results);
      } catch (err) {
        if (err.name === 'AbortError') return;
        console.error('Portal search error:', err);
        setSearchResults([]);
      } finally {
        if (!controller.signal.aborted) setIsSearching(false);
      }
    },
    [portal]
  );

  const handleSearchInputChange = (e) => {
    const value = e.target.value;
    setSearchTerm(value);
    if (searchDebounceRef.current) clearTimeout(searchDebounceRef.current);
    if (!value.trim()) {
      if (searchAbortRef.current) searchAbortRef.current.abort();
      setSearchResults([]);
      setIsSearching(false);
      return;
    }
    searchDebounceRef.current = setTimeout(() => {
      searchPortal(value);
    }, 500);
  };

  const handleSelect = (item) => {
    setSearchTerm('');
    setSearchResults([]);
    if (onSelect) onSelect(item);
  };

  if (!portal) return null;

  return (
    <div className="form-group">
      <label htmlFor="portalSearch">Search Portal for Services:</label>
      <div className="portal-search-row">
        <input
          type="text"
          id="portalSearch"
          placeholder="Search by title or keyword…"
          autoComplete="off"
          value={searchTerm}
          onChange={handleSearchInputChange}
          disabled={disabled}
        />
        <Search size={16} className="portal-search-icon" />
      </div>
      {isSearching && (
        <div className="portal-search-hint">Searching…</div>
      )}
      {searchResults.length > 0 && (
        <ul className="portal-search-results">
          {searchResults.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                className="portal-search-result-btn"
                onClick={() => handleSelect(item)}
              >
                <span className="portal-search-result-info">
                  <span className="portal-search-result-title">
                    {item.title}
                    {(item.sourceJSON?.contentStatus || '').includes('authoritative') && (
                      <span className="portal-search-result-auth" title="Recommended by your organization">
                        <CircleCheck size={12} />
                        Authoritative
                      </span>
                    )}
                  </span>
                  <span className="portal-search-result-owner">
                    {item.owner}
                  </span>
                </span>
                <span className="portal-search-result-type">
                  {item.type}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {!isSearching && searchTerm.trim() && searchResults.length === 0 && (
        <div className="portal-search-hint">No services found.</div>
      )}
    </div>
  );
};

export default PortalSearch;
