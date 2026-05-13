import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode
} from 'react';
import OAuthInfo from '@arcgis/core/identity/OAuthInfo';
import esriId from '@arcgis/core/identity/IdentityManager';
import Portal from '@arcgis/core/portal/Portal';
import type Credential from '@arcgis/core/identity/Credential';
import { useConfig } from './ConfigContext';
import i18n from '../i18n';

interface PortalEntry {
  portalUrl: string;
  appId: string;
  groupId: string | null;
}

/**
 * Normalize config to always produce an array of portal entries.
 * Supports both legacy single-portal and new multi-portal config shapes.
 * Entries missing portalUrl or appId are filtered out with a console warning.
 */
function resolvePortals(arcgis: any): PortalEntry[] {
  if (!arcgis) return [];

  let raw: PortalEntry[] = [];

  // New format: arcgis.portals array
  if (Array.isArray(arcgis.portals) && arcgis.portals.length > 0) {
    raw = arcgis.portals.map((p: any) => ({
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

  return raw.filter((p) => {
    if (!p.portalUrl || !p.appId) {
      console.warn('Ignoring portal entry with missing portalUrl or appId:', p);
      return false;
    }
    return true;
  });
}

export interface AuthUser {
  username: string;
  fullName: string;
  email: string;
  thumbnail: string;
  portal: Portal;
}

export interface AuthContextType {
  authDisabled: boolean;
  user: AuthUser | null;
  credential: Credential | null;
  isLoading: boolean;
  error: string | null;
  portals: PortalEntry[];
  signIn: (portalEntry?: PortalEntry) => Promise<void>;
  signOut: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const config = useConfig();

  const disableAuth = config.arcgis?.disableAuth ?? false;

  const [user, setUser] = useState<AuthUser | null>(null);
  const [credential, setCredential] = useState<Credential | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [authDisabled, setAuthDisabled] = useState(false);

  const arcgis = config.arcgis;
  const portals = useMemo(() => resolvePortals(arcgis), [arcgis]);

  const loadUserProfile = useCallback(
    async (cred: Credential, portalEntry: PortalEntry) => {
      try {
        const portal = new Portal({
          url: portalEntry.portalUrl,
          authMode: 'immediate'
        });

        await portal.load();
        const portalUser = portal.user;
        if (!portalUser) {
          setError(i18n.t('auth.profileLoadFailed'));
          esriId.destroyCredentials();
          setUser(null);
          setCredential(null);
          return;
        }

        // Check group membership if required for this portal
        if (portalEntry.groupId) {
          const groups = await portalUser.fetchGroups();
          const isMember = groups.some((g) => g.id === portalEntry.groupId);
          if (!isMember) {
            setError(i18n.t('auth.groupDenied'));
            setUser(null);
            setCredential(null);
            return;
          }
        }

        setCredential(cred);
        setUser({
          username: portalUser.username,
          fullName: portalUser.fullName ?? '',
          email: portalUser.email ?? '',
          thumbnail: portalUser.thumbnailUrl ?? '',
          portal
        });
      } catch (err) {
        console.error('Error loading user profile:', err);
        setError(i18n.t('auth.profileLoadFailed'));
        esriId.destroyCredentials();
        setUser(null);
        setCredential(null);
      }
    },
    []
  );

  useEffect(() => {
    if (disableAuth) {
      setAuthDisabled(true);
      setIsLoading(false);
      return;
    }

    if (portals.length === 0) {
      // Auth is enabled but no valid portals configured — fail closed
      setError(i18n.t('login.noPortals'));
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
        setError(i18n.t('auth.initFailed'));
        console.error('Auth initialization error:', err);
        setIsLoading(false);
      }
    };

    initializeAuth();
  }, [disableAuth, portals, loadUserProfile]);

  const signIn = async (portalEntry?: PortalEntry) => {
    if (portals.length === 0) {
      setError(i18n.t('auth.configRequired'));
      return;
    }

    const targets = portalEntry ? [portalEntry] : portals;

    try {
      setError(null);
      setIsLoading(true);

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

      setError(i18n.t('auth.signInFailed'));
    } catch (err) {
      console.error('Sign in error:', err);
      setError(i18n.t('auth.signInFailed'));
    } finally {
      setIsLoading(false);
    }
  };

  const signOut = () => {
    esriId.destroyCredentials();
    setUser(null);
    setCredential(null);
    setError(null);
    window.location.reload();
  };

  const value: AuthContextType = {
    authDisabled,
    user,
    credential,
    isLoading,
    error,
    portals,
    signIn,
    signOut,
    isAuthenticated: !!user
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthContext;
