import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode
} from 'react';
import i18n from '../i18n';

interface Config {
  [key: string]: any;
}

interface ConfigContextType {
  config: Config;
  updateLayerRenderer: (layerTitle: string, renderer: any) => void;
}

const ConfigContext = createContext<ConfigContextType | undefined>(undefined);

export const useConfig = () => {
  const context = useContext(ConfigContext);
  if (!context) {
    throw new Error(i18n.t('errors.configProvider'));
  }
  return context.config;
};

export const useConfigContext = () => {
  const context = useContext(ConfigContext);
  if (!context) {
    throw new Error(i18n.t('errors.configContext'));
  }
  return context;
};

export const ConfigProvider = ({ children }: { children: ReactNode }) => {
  const [config, setConfig] = useState<Config | undefined>(undefined);

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}config.json`)
      .then((res) => res.json())
      .then(setConfig)
      .catch(() => setConfig({}));
  }, []);

  const updateLayerRenderer = (layerTitle: string, renderer: any) => {
    setConfig((prevConfig) => {
      if (!prevConfig) return prevConfig;

      return {
        ...prevConfig,
        layers: {
          ...prevConfig.layers,
          [layerTitle]: {
            ...prevConfig.layers?.[layerTitle],
            renderer
          }
        }
      };
    });
  };

  if (!config) return null;

  return (
    <ConfigContext.Provider value={{ config, updateLayerRenderer }}>
      {children}
    </ConfigContext.Provider>
  );
};
