import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode
} from 'react';
import { useConfig } from './ConfigContext';
import { useAuthenticatedFetch } from '../hooks/useAuthenticatedFetch';
import i18n from '../i18n';

interface KBModel {
  kb_name: string;
  kb_path: string;
}

export type KBStatus = 'loading' | 'available' | 'legacy' | 'error';

interface MetaContextType {
  knowledgeBase: string;
  setKnowledgeBase: (kb: string) => void;
  graphName: string;
  setGraphName: (name: string) => void;
  kbList: KBModel[];
  graphList: string[];
  kbStatus: KBStatus;
  /** non-null when kbStatus is 'error' */
  kbError: string | null;
}

const MetaContext = createContext<MetaContextType | undefined>(undefined);

export const useMeta = () => {
  const ctx = useContext(MetaContext);
  if (!ctx) {
    throw new Error(i18n.t('errors.metaProvider'));
  }
  return ctx;
};

export const MetaProvider = ({ children }: { children: ReactNode }) => {
  const config = useConfig();
  const authenticatedFetch = useAuthenticatedFetch();

  const defaultKB = config.api?.defaultKB ?? '';
  const defaultGraph = config.api?.defaultGraph ?? '';

  const [knowledgeBase, setKnowledgeBase] = useState(defaultKB);
  const [graphName, setGraphName] = useState(defaultGraph);
  const [kbList, setKbList] = useState<KBModel[]>([]);
  const [graphList, setGraphList] = useState<string[]>([]);
  const [kbStatus, setKbStatus] = useState<KBStatus>('loading');
  const [kbError, setKbError] = useState<string | null>(null);

  const baseUrl = (config.api?.baseUrl ?? '').replace(/\/+$/, '');

  // Fetch KB list on mount
  useEffect(() => {
    if (!baseUrl) return;
    authenticatedFetch(`${baseUrl}/kbase`)
      .then((res) => {
        if (res.ok) return res.json();
        // 404 → server doesn't support KB endpoints (legacy mode)
        if (res.status === 404) return [];
        // Other HTTP errors → surface to user
        throw new Error(`${res.status} ${res.statusText}`);
      })
      .then((list: KBModel[]) => {
        setKbError(null);
        if (Array.isArray(list) && list.length > 0) {
          setKbList(list);
          setKbStatus('available');
          setKnowledgeBase((prev: string) => prev || list[0].kb_name);
        } else {
          setKbList([]);
          setKbStatus('legacy');
          setKnowledgeBase('');
          setGraphName('');
        }
      })
      .catch((err: unknown) => {
        setKbList([]);
        setKbStatus('error');
        setKnowledgeBase('');
        setGraphName('');
        setKbError(err instanceof Error ? err.message : 'Failed to fetch knowledge bases');
      });
  }, [baseUrl, authenticatedFetch]);

  // Fetch graph list when KB changes
  useEffect(() => {
    if (!baseUrl || !knowledgeBase) {
      setGraphList([]);
      setGraphName('');
      return;
    }
    authenticatedFetch(`${baseUrl}/${encodeURIComponent(knowledgeBase)}/graphs`)
      .then((res) => (res.ok ? res.json() : { names: [] }))
      .then((data: { names: string[] }) => {
        const names = data.names ?? [];
        setGraphList(names);
        setGraphName((prev: string) =>
          names.length > 0 && !names.includes(prev) ? names[0] :
          names.length === 0 ? '' : prev
        );
      })
      .catch(() => {
        setGraphList([]);
        setGraphName('');
      });
  }, [baseUrl, knowledgeBase, authenticatedFetch]);

  return (
    <MetaContext.Provider
      value={{
        knowledgeBase,
        setKnowledgeBase,
        graphName,
        setGraphName,
        kbList,
        graphList,
        kbStatus,
        kbError
      }}
    >
      {children}
    </MetaContext.Provider>
  );
};

export default MetaContext;
