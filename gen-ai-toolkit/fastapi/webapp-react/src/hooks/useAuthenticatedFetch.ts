import { useCallback } from 'react';
import { useAuth } from './useAuth';

/**
 * Custom hook that provides an authenticated fetch function.
 * Automatically adds Authorization: Bearer {token} header to all requests
 * when authentication is enabled and a valid credential exists.
 */
export const useAuthenticatedFetch = () => {
  const { credential, authDisabled } = useAuth();

  return useCallback(
    async (url: string, options: RequestInit = {}): Promise<Response> => {
      const fetchOptions = { ...options };

      if (!authDisabled && credential?.token) {
        const headers = new Headers(options.headers);
        headers.set('Authorization', `Bearer ${credential.token}`);
        fetchOptions.headers = headers;
      }

      return fetch(url, fetchOptions);
    },
    [credential, authDisabled]
  );
};

export default useAuthenticatedFetch;
