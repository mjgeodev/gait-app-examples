import { useState } from 'react';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';
import type { ViewType } from '../types/app-types.ts';

export function useViewToggle(
  geoDocuments: Record<string, { name: string; layer: GeoJSONLayer }>,
  activeGeoDocuments: string[]
) {
  const [view, setView] = useState<ViewType>('map');
  const [mapRef, setMapRef] = useState<HTMLArcgisMapElement | null>(null);
  const [sceneRef, setSceneRef] = useState<HTMLArcgisSceneElement | null>(null);

  const handleViewToggle = (scene: boolean) => {
    if (scene === undefined) {
      scene = view !== 'scene';
    }
    setView(scene ? 'scene' : 'map');

    if (!sceneRef || !mapRef) return;

    if (scene) {
      syncMapToScene(mapRef, sceneRef);
      addActiveLayersToView(sceneRef, geoDocuments, activeGeoDocuments);
    } else {
      syncSceneToMap(sceneRef, mapRef);
      addActiveLayersToView(mapRef, geoDocuments, activeGeoDocuments);
    }
  };

  return {
    view,
    setView,
    mapRef,
    setMapRef,
    sceneRef,
    setSceneRef,
    handleViewToggle
  };
}

function syncMapToScene(
  mapRef: HTMLArcgisMapElement,
  sceneRef: HTMLArcgisSceneElement
) {
  sceneRef.cameraTilt = 0;
  sceneRef.center = mapRef.center;
  sceneRef.zoom = mapRef.zoom;
  sceneRef.scale = mapRef.scale;
  sceneRef.cameraHeading = -(mapRef.rotation || 0);
}

function syncSceneToMap(
  sceneRef: HTMLArcgisSceneElement,
  mapRef: HTMLArcgisMapElement
) {
  mapRef.center = sceneRef.center;
  mapRef.zoom = sceneRef.zoom;
  mapRef.scale = sceneRef.scale;
  mapRef.rotation = -(sceneRef.cameraHeading || 0);
}

function addActiveLayersToView(
  ref: HTMLArcgisMapElement | HTMLArcgisSceneElement,
  geoDocuments: Record<string, { name: string; layer: GeoJSONLayer }>,
  activeGeoDocuments: string[]
) {
  if (ref?.view?.map && activeGeoDocuments.length > 0) {
    activeGeoDocuments.forEach((docId) => {
      const doc = geoDocuments[docId];
      if (doc && ref.view?.map) {
        ref.view.map.add(doc.layer);
      }
    });
  }
}
