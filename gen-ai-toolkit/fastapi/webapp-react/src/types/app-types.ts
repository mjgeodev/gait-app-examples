import React from 'react';

export interface CardStack {
  key: string;
  node: React.ReactNode;
}

export type MapElement = HTMLArcgisMapElement | HTMLArcgisSceneElement;
export type ViewType = 'map' | 'scene';

export interface MapRefs {
  mapRef: HTMLArcgisMapElement | null;
  sceneRef: HTMLArcgisSceneElement | null;
}
