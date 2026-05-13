import { useTranslation } from 'react-i18next';
import { useAuth } from '../hooks/useAuth';
import Login from '../components/Login/Login';
import { LoadingSpinner } from '../components/Login/StyledLogin';
import type { ReactNode } from 'react';

const ProtectedRoute = ({ children }: { children: ReactNode }) => {
  const { t } = useTranslation();
  const { authDisabled, isAuthenticated, isLoading } = useAuth();

  if (authDisabled) {
    return <>{children}</>;
  }

  if (isLoading) {
    return (
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '100vh',
          gap: '20px'
        }}
      >
        <LoadingSpinner />
        <p style={{ color: '#999' }}>{t('login.loading')}</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Login />;
  }

  return <>{children}</>;
};

export default ProtectedRoute;
