import '@arcgis/map-components/components/arcgis-map';
import '@arcgis/map-components/components/arcgis-scene';
import '@arcgis/map-components/components/arcgis-popup';
import Basemap from '@arcgis/core/Basemap.js';
import PortalItem from '@arcgis/core/portal/PortalItem.js';
import VectorTileLayer from '@arcgis/core/layers/VectorTileLayer.js';
import { useRef, type ReactNode, useEffect, useState } from 'react';
import styled from 'styled-components';
import { useConfig } from '../../contexts/ConfigContext';
import { motion } from 'motion/react';
import Environment from '@arcgis/core/webscene/Environment';

interface MapProps {
  view: 'map' | 'scene';
  setMapRef: (mapRef: HTMLArcgisMapElement) => void;
  setSceneRef: (sceneRef: HTMLArcgisSceneElement) => void;
  children?: ReactNode;
}

const StyledMapContainer = styled(motion.div)`
  arcgis-map,
  arcgis-scene {
    display: block;
    height: 100vh;
    --esri-view-outline-color: none;
  }

  /* Remove blue-outline on Map Focus */
  .esri-view .esri-view-surface:focus::after {
    outline-color: transparent;
  }

  /* Remove license attribution */
  // .esri-attribution {
  //   display: none;
  // }
`;

const Map = ({ view, setMapRef, setSceneRef, children }: MapProps) => {
  const config = useConfig();
  const mapRef = useRef<HTMLArcgisMapElement>(null);
  const sceneRef = useRef<HTMLArcgisSceneElement>(null);
  const [basemap, setBasemap] = useState<Basemap | string>('dark-gray');

  // Create basemap from provided config (supports styleUrl, url, portal item, or string)  
  useEffect(() => {
    const basemapConfig = config.map.basemap;
    
    if (basemapConfig && typeof basemapConfig === 'object' && basemapConfig.styleUrl) {
      // Create Basemap from style URL (for custom vector tile styles)
      const vectorTileLayer = new VectorTileLayer({
        style: basemapConfig.styleUrl
      });
      
      const customBasemap = new Basemap({
        baseLayers: [vectorTileLayer],
        title: basemapConfig.title || 'Custom Basemap'
      });
      
      setBasemap(customBasemap);
    } else if (basemapConfig && typeof basemapConfig === 'object' && basemapConfig.url) {
      // Create Basemap from VectorTileServer URL
      const vectorTileLayer = new VectorTileLayer({
        url: basemapConfig.url
      });
      
      const customBasemap = new Basemap({
        baseLayers: [vectorTileLayer],
        title: basemapConfig.title || 'Custom Basemap'
      });
      
      setBasemap(customBasemap);
    } else if (basemapConfig && typeof basemapConfig === 'object' && basemapConfig.portalUrl && basemapConfig.itemId) {
      // Create Basemap from portal item
      const portalItem = new PortalItem({
        id: basemapConfig.itemId,
        portal: {
          url: basemapConfig.portalUrl
        }
      });
      
      const customBasemap = new Basemap({
        portalItem: portalItem
      });
      
      setBasemap(customBasemap);
    } else if (basemapConfig && typeof basemapConfig === 'string') {
      // Use string basemap ID or name
      setBasemap(basemapConfig);
    } else {
      // Default fallback
      setBasemap('dark-gray');
    }
  }, [config.map.basemap]);

  const handleMapReady = () => {
    if (mapRef.current) {
      setMapRef(mapRef.current);
      mapRef.current.center = config.map.defaults.center;
      mapRef.current.zoom = config.map.defaults.zoom;
      const popup = mapRef.current.popupElement;
      if (popup) {
        popup.defaultPopupTemplateEnabled = true;
        popup.dockOptions = { position: 'bottom-right' };
      }
    }
    if (sceneRef.current) {
      setSceneRef(sceneRef.current);
    }
  };

  const handleSceneReady = () => {
    if (sceneRef.current) {
      setSceneRef(sceneRef.current);
    }
    const popup = sceneRef.current?.popupElement;
    if (popup) {
      popup.defaultPopupTemplateEnabled = true;
      popup.dockOptions = { position: 'bottom-right' };
    }
  };

  const sceneProperties = new Environment({
    atmosphereEnabled: false,
  });

  return (
    <StyledMapContainer
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 2, type: 'spring' }}
    >
      <arcgis-map
        style={view !== 'map' ? { display: 'none' } : {}}
        ref={mapRef}
        onarcgisViewReadyChange={handleMapReady}
        basemap={basemap}
        popupComponentEnabled
        className={`gen-ai-canvas ${
          view === 'map' ? 'active-gen-ai-canvas' : ''
        }`}
      ></arcgis-map>
      <arcgis-scene
        style={view !== 'scene' ? { display: 'none' } : {}}
        ref={sceneRef}
        onarcgisViewReadyChange={handleSceneReady}
        basemap={basemap}
        ground="world-elevation"
        environment={sceneProperties as any} // Type assertion to bypass unnecessarily strict typing for environment properties
        popupComponentEnabled
        className={`gen-ai-canvas ${
          view === 'scene' ? 'active-gen-ai-canvas' : ''
        }`}
      ></arcgis-scene>
      {children}
    </StyledMapContainer>
  );
};

export default Map;
