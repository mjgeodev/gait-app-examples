import { useAuth } from '../hooks/useAuth';
import Login from './Login';

const ProtectedRoute = ({ children }) => {
  const { authDisabled, isAuthenticated, isLoading } = useAuth();

  console.log({ authDisabled });

  if (!authDisabled && isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  if (!authDisabled && !isAuthenticated) {
    return <Login />;
  }

  return children;
};

export default ProtectedRoute;
