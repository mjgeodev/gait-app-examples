import { useContext } from 'react';
import AuthContext, { type AuthContextType } from '../contexts/AuthContext';
import i18n from '../i18n';

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error(i18n.t('errors.authProvider'));
  }
  return context;
};

export default useAuth;
