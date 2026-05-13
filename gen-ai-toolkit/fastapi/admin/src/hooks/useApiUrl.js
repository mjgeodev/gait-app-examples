import { useContext, useCallback } from 'react';
import AuthContext from '../contexts/AuthContext';
import MetaContext from '../contexts/MetaContext';

/**
 * Custom hook to construct API URLs based on configuration
 *
 * @returns {function} getApiUrl - Function to get API URL for a given endpoint
 */
export const useApiUrl = () => {
  const { config } = useContext(AuthContext);
  const { knowledgeBase } = useContext(MetaContext);

  /**
   * Constructs the full API URL for a given endpoint
   * @param {string} endpoint - The API endpoint (e.g., '/layer', '/layers')
   * @returns {string} The full API URL including the configured basename and knowledgeBase parameter
   */
  const getApiUrl = useCallback(
    (endpoint, useKb, useCustomParam) => {
      // If no config is loaded yet, return the endpoint as-is (fallback behavior)
      if (!config) {
        return endpoint;
      }

      // Get the base URL from config, default to empty string (current domain)
      const baseUrl = config.api?.baseUrl || '';

      // Ensure endpoint starts with '/'
      const normalizedEndpoint = endpoint.startsWith('/')
        ? endpoint
        : `/${endpoint}`;

      // Build base portion of URL
      let normalizedBaseUrl = '';
      if (baseUrl) {
        normalizedBaseUrl = baseUrl.endsWith('/')
          ? baseUrl.slice(0, -1)
          : baseUrl;
      }

      // When a KB-scoped request is made but no KB is selected yet, return
      // null so callers can skip the fetch and avoid spurious 404s.
      if (useKb && !knowledgeBase) {
        return null;
      }

      // If useKb and knowledgeBase is set, insert kb_name as path prefix
      let fullUrl;
      if (useKb && knowledgeBase) {
        fullUrl = `${normalizedBaseUrl}/${encodeURIComponent(
          knowledgeBase
        )}${normalizedEndpoint}`;
      } else {
        fullUrl = normalizedBaseUrl
          ? `${normalizedBaseUrl}${normalizedEndpoint}`
          : normalizedEndpoint;
      }

      // Custom param support remains unchanged
      if (useCustomParam && useCustomParam.key && useCustomParam.value) {
        const separator = fullUrl.includes('?') ? '&' : '?';
        fullUrl += `${separator}${useCustomParam.key}=${encodeURIComponent(
          useCustomParam.value
        )}`;
      }

      return fullUrl;
    },
    [config, knowledgeBase]
  );

  return { getApiUrl };
};

export default useApiUrl;
