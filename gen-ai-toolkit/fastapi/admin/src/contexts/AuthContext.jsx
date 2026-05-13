import { createContext, useEffect, useState, useCallback, useMemo } from 'react';
import OAuthInfo from '@arcgis/core/identity/OAuthInfo';
import esriId from '@arcgis/core/identity/IdentityManager';
import Portal from '@arcgis/core/portal/Portal';

const AuthContext = createContext();

/**
 * Normalize config to always produce an array of portal entries.
 * Supports both legacy single-portal and new multi-portal config shapes.
 * Entries missing portalUrl or appId are filtered out with a console warning.
 */
function resolvePortals(arcgis) {
  if (!arcgis) return [];

  let raw = [];

  // New format: arcgis.portals array
  if (Array.isArray(arcgis.portals) && arcgis.portals.length > 0) {
    raw = arcgis.portals.map((p) => ({
      portalUrl: p.portalUrl,
      appId: p.appId ?? arcgis.appId ?? '',
      groupId: p.groupId ?? null
    }));
  }
  // Legacy format: single portalUrl + appId + requiredGroupId
  else if (arcgis.portalUrl && arcgis.appId) {
    raw = [
      {
        portalUrl: arcgis.portalUrl,
        appId: arcgis.appId,
        groupId: arcgis.requiredGroupId ?? null
      }
    ];
  }

  const valid = raw.filter((p) => {
    if (!p.portalUrl || !p.appId) {
      console.warn('Ignoring portal entry with missing portalUrl or appId:', p);
      return false;
    }
    return true;
  });

  return valid;
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [credential, setCredential] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [config, setConfig] = useState(null);
  const [error, setError] = useState(null);
  const [authDisabled, setAuthDisabled] = useState(false);

  // Load config on mount
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const response = await fetch('/admin/config.json');
        if (!response.ok) {
          throw new Error('Failed to load configuration');
        }
        const configData = await response.json();
        setConfig(configData);
      } catch (err) {
        setError(
          'Failed to load configuration. Please ensure config.json exists with valid ArcGIS AppID.'
        );
        console.error('Config loading error:', err);
        setIsLoading(false);
      }
    };

    loadConfig();
  }, []);

  const portals = useMemo(() => resolvePortals(config?.arcgis), [config]);

  const loadUserProfile = useCallback(
    async (cred, portalEntry) => {
      try {
        const portal = new Portal({
          url: portalEntry.portalUrl,
          authMode: 'immediate'
        });

        await portal.load();

        // Check group membership if required for this portal
        if (portalEntry.groupId) {
          const groups = await portal.user.fetchGroups();
          const isMember = groups.some((g) => g.id === portalEntry.groupId);
          if (!isMember) {
            setError(
              'Access denied. You must be a member of the authorized group to access this application.'
            );
            return;
          }
        }

        setCredential(cred);
        setUser({
          username: portal.user.username,
          fullName: portal.user.fullName,
          email: portal.user.email,
          thumbnail: portal.user.thumbnailUrl,
          portal: portal
        });
      } catch (err) {
        console.error('Error loading user profile:', err);
        setError('Failed to load user profile');
      }
    },
    []
  );

  // Initialize ArcGIS authentication
  useEffect(() => {
    // Wait until config has actually loaded before making any auth decisions
    if (!config) return;

    if (config.arcgis?.disableAuth) {
      setAuthDisabled(true);
      setIsLoading(false);
      return;
    }

    if (portals.length === 0) {
      setIsLoading(false);
      return;
    }

    const initializeAuth = async () => {
      try {
        // Register OAuth info for each portal
        const oauthInfos = portals.map(
          (p) =>
            new OAuthInfo({
              appId: p.appId,
              portalUrl: p.portalUrl,
              popup: false,
              flowType: 'authorization-code'
            })
        );
        esriId.registerOAuthInfos(oauthInfos);

        // Try to find an existing session on any of the configured portals
        for (let i = 0; i < oauthInfos.length; i++) {
          try {
            const cred = await esriId.checkSignInStatus(
              oauthInfos[i].portalUrl + '/sharing/rest'
            );
            if (cred) {
              await loadUserProfile(cred, portals[i]);
              break;
            }
          } catch {
            // Not signed in on this portal — try the next
          }
        }

        setIsLoading(false);
      } catch (err) {
        setError('Failed to initialize ArcGIS authentication');
        console.error('Auth initialization error:', err);
        setIsLoading(false);
      }
    };

    initializeAuth();
  }, [config, portals, loadUserProfile]);

  const signIn = async (portalEntry) => {
    if (portals.length === 0) {
      setError('ArcGIS configuration not loaded');
      return;
    }

    // If a specific portal was chosen, use it directly
    const targets = portalEntry ? [portalEntry] : portals;

    try {
      setError(null);

      for (const entry of targets) {
        try {
          const cred = await esriId.getCredential(
            entry.portalUrl + '/sharing/rest'
          );
          await loadUserProfile(cred, entry);
          return;
        } catch {
          // This portal didn't work — try the next
        }
      }

      setError('Failed to sign in. Please try again.');
    } catch (err) {
      console.error('Sign in error:', err);
      setError('Failed to sign in. Please try again.');
    }
  };

  const signOut = () => {
    esriId.destroyCredentials();
    setUser(null);
    setCredential(null);
    setError(null);
    window.location.reload();
  };

  const value = {
    authDisabled,
    user,
    credential,
    isLoading,
    error,
    config,
    portals,
    signIn,
    signOut,
    isAuthenticated: !!user
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthContext;
