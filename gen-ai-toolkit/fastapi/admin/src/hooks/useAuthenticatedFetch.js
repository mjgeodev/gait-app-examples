import { useContext, useCallback } from 'react';
import AuthContext from '../contexts/AuthContext';

/**
 * Custom hook that provides an authenticated fetch function
 * Automatically adds Authorization: Bearer {token} header to all requests
 *
 * @returns {function} authenticatedFetch - A fetch function that includes auth headers
 */
export const useAuthenticatedFetch = () => {
  const { credential, authDisabled } = useContext(AuthContext);

  /**
   * Performs a fetch request with authentication headers
   * @param {string} url - The URL to fetch
   * @param {RequestInit} options - Standard fetch options (method, headers, body, etc.)
   * @returns {Promise<Response>} The fetch response
   */
  const authenticatedFetch = useCallback(
    async (url, options = {}) => {
      // Clone options to avoid mutating the original
      const fetchOptions = { ...options };

      // Only add auth header if authentication is enabled and we have a token
      if (!authDisabled && credential?.token) {
        const headers = new Headers(options.headers);
        headers.set('Authorization', `Bearer ${credential.token}`);
        fetchOptions.headers = headers;
      }

      return fetch(url, fetchOptions);
    },
    [credential, authDisabled]
  );

  return authenticatedFetch;
};

export default useAuthenticatedFetch;
