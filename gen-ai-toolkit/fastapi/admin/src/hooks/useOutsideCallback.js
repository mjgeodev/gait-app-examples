import { useEffect } from 'react';

/**
 * Hook that executes callback function if clicks detected outside of ref
 */
function useOutsideCallback(ref, callback) {
  useEffect(() => {
    /**
     * Callback if clicked on outside of element
     */
    function handleClickOutside(event) {
      if (ref.current && !ref.current.contains(event.target)) {
        callback(event);
      }
    }
    // Bind the event listener
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      // Unbind the event listener on clean up
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [ref, callback]);
}

export default useOutsideCallback;
