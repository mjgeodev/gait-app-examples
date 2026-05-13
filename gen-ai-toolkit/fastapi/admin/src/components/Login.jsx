import { useAuth } from '../hooks/useAuth';
import { portalLabel } from '../utils';
import './Login.css';

const Login = () => {
  const { signIn, error, isLoading, portals } = useAuth();

  if (isLoading) {
    return (
      <div className="login-container">
        <div className="login-card">
          <div className="loading-spinner"></div>
          <h2>Loading...</h2>
          <p>Initializing ArcGIS authentication...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="login-container">
      <div className="login-card">
        <div className="login-header">
          <h1>GenAI Toolkit Admin</h1>
          <p></p>
        </div>

        {error && (
          <div className="error-message">
            <p>{error}</p>
          </div>
        )}

        {portals.length === 0 ? (
          <div className="error-message">
            <p>No ArcGIS portals configured. Check your config.json.</p>
          </div>
        ) : portals.length === 1 ? (
          <button
            className="sign-in-button"
            onClick={() => signIn(portals[0])}
            disabled={isLoading}
          >
            Sign in with ArcGIS
          </button>
        ) : (
          <div className="portal-list">
            <p className="portal-list-label">Sign in with ArcGIS</p>
            {portals.map((portal) => (
              <button
                key={portal.portalUrl}
                className="portal-button"
                onClick={() => signIn(portal)}
                disabled={isLoading}
              >
                {portalLabel(portal.portalUrl)}
              </button>
            ))}
          </div>
        )}

        <div className="login-info">
          <p>You need an ArcGIS account to access this application.</p>
        </div>
      </div>
    </div>
  );
};

export default Login;
