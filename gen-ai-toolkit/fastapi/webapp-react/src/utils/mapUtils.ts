import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';
import Extent from '@arcgis/core/geometry/Extent';
import i18n from '../i18n';
import type { GeoJsonData } from '../types/genai-types';
import type { MapElement } from '../types/app-types';

/**
 * Retrieves all canvas elements from the document
 */
export function retrieveCanvasElements(): NodeListOf<MapElement> {
  return document.querySelectorAll('.gen-ai-canvas') as NodeListOf<MapElement>;
}

/**
 * Retrieves the currently active canvas
 */
export function retrieveActiveCanvas(): MapElement {
  return document.querySelector('.active-gen-ai-canvas') as MapElement;
}

/**
 * Clears all layers from all map elements
 */
export function clearLayers(): void {
  const mapElements = retrieveCanvasElements();

  mapElements.forEach((mapEl: MapElement) => {
    if (!mapEl) return;

    if (mapEl.view?.popup) {
      mapEl.view.closePopup();
    }

    if (mapEl.map) {
      const layersToRemove: any[] = [];
      mapEl.map.layers.forEach((layer) => {
        if (layer.type === 'geojson') {
          layersToRemove.push(layer);
        }
      });

      layersToRemove.forEach((layer) => {
        if (mapEl.map) {
          mapEl.map.remove(layer);
        }
      });
    }
  });
}

/**
 * Clears a specific layer by ID
 */
export function clearLayer(layerId: string): void {
  const mapElements = retrieveCanvasElements();

  mapElements.forEach((mapEl: MapElement) => {
    if (!mapEl?.map) return;

    if (mapEl.view?.popup) {
      mapEl.view.closePopup();
    }

    mapEl.map.layers.forEach((layer) => {
      if (layer.id === layerId && mapEl.map) {
        mapEl.map.remove(layer);
      }
    });
  });
}

/**
 * Clears all layers with a specific name (title)
 */
export function clearLayerByName(layerName: string): void {
  const mapElements = retrieveCanvasElements();

  mapElements.forEach((mapEl: MapElement) => {
    if (!mapEl?.map) return;

    if (mapEl.view?.popup) {
      mapEl.view.closePopup();
    }

    const layersToRemove: any[] = [];
    mapEl.map.layers.forEach((layer) => {
      if (layer.type === 'geojson' && layerName && layer.title === layerName) {
        layersToRemove.push(layer);
      }
    });

    layersToRemove.forEach((layer) => {
      if (mapEl.map) {
        mapEl.map.remove(layer);
      }
    });
  });
}

/**
 * Renders GeoJSON data to a map
 * @param geojson - The GeoJSON data to render
 * @param layerTitle - The title for the layer
 * @param mapEl - The map element to render to
 * @param layerId - The unique identifier for the layer
 * @param config - Optional configuration object containing layer settings
 * @param updateConfigRenderer - Optional callback to update config state with the renderer when a default renderer is used
 */
export async function renderGeoJsonToMap(
  geojson: GeoJsonData,
  layerTitle: string,
  mapEl: MapElement,
  layerId: string,
  config?: any,
  updateConfigRenderer?: (layerTitle: string, renderer: any) => void
): Promise<GeoJSONLayer | undefined> {
  if (!mapEl || !geojson) return;

  try {
    // Determine geometry type from first feature
    const firstFeature = geojson.features?.[0];
    const geometryType = firstFeature?.geometry?.type;

    let defaultRenderer: any;
    if (geometryType === 'Point' || geometryType === 'MultiPoint') {
      // Default point symbol: Orange circle
      defaultRenderer = {
        type: 'simple',
        symbol: {
          type: 'simple-marker',
          color: [255, 144, 0, 1],
          size: 3.75,
          outline: {
            color: [255, 255, 255, 255],
            width: 0.5
          }
        }
      };
    } else if (
      geometryType === 'LineString' ||
      geometryType === 'MultiLineString'
    ) {
      // Extracted from webmap layer: "Lines - Lines - Teal"
      defaultRenderer = {
        type: 'simple',
        symbol: {
          type: 'simple-line',
          color: [78, 204, 189, 1],
          width: 0.75,
          style: 'solid'
        }
      };
    } else {
      // Polygon or MultiPolygon
      // Extracted from webmap layer: "Polygons - Polygon - Blue"
      defaultRenderer = {
        type: 'simple',
        symbol: {
          type: 'simple-fill',
          color: [92, 152, 171, 79],
          outline: {
            color: [108, 186, 212, 255],
            width: 0.938
          }
        }
      };
    }

    // Determine which renderer to use
    const rendererToUse = config?.layers?.[layerTitle]?.renderer || defaultRenderer;
    const shouldBackfill = !config?.layers?.[layerTitle]?.renderer && !!updateConfigRenderer;

    // Backfill config state with default renderer if needed
    if (shouldBackfill) {
      try {
        updateConfigRenderer(layerTitle, defaultRenderer);
      } catch (error) {
        console.error(`Failed to backfill renderer for layer "${layerTitle}":`, error);
        // Continue - layer will still render correctly
      }
    }

    const geojsonLayer = new GeoJSONLayer({
      url: URL.createObjectURL(
        new Blob([JSON.stringify(geojson)], { type: 'application/json' })
      ),
      title: layerTitle || i18n.t('map.defaultLayerTitle'),
      id: layerId,
      popupEnabled: true,
      labelsVisible: true,
      ...(config?.layers?.[layerTitle]?.popupTemplate ? {popupTemplate: config?.layers?.[layerTitle]?.popupTemplate} : {}),
      renderer: rendererToUse
    });

    // Handle extent navigation
    if (geojson.bbox) {
      const [xmin, ymin, xmax, ymax] = geojson.bbox;

      // Check if bbox represents a point (zero area)
      if (xmin === xmax && ymin === ymax) {
        // For a point, use goTo with a point geometry and zoom level
        mapEl.view
          .goTo(
            { center: [xmin, ymin], zoom: 15 },
            { animate: true, duration: 1000 }
          )
          .catch((err) => console.error(i18n.t('errors.navigatePoint'), err));
      } else {
        const resultExtent = new Extent({ xmin, ymin, xmax, ymax });
        mapEl.view
          .goTo(resultExtent, { animate: true, duration: 1000 })
          .catch((err) => console.error(i18n.t('errors.navigateExtent'), err));
      }
    } else {
      geojsonLayer
        .when(() => geojsonLayer.queryExtent())
        .then((response) => {
          if (response.extent) {
            mapEl.view
              .goTo(response.extent, { animate: true, duration: 1000 })
              .catch((err) => console.error(i18n.t('errors.navigateExtent'), err));
          }
        })
        .catch((err) => console.error(i18n.t('errors.queryExtent'), err));
    }

    // Clear existing layers with the same name and add the new one
    clearLayerByName(layerTitle);
    if (mapEl.map) {
      mapEl.map.add(geojsonLayer);
    }

    return geojsonLayer;
  } catch (error) {
    console.error(i18n.t('errors.renderGeoJSON'), error);
    return undefined;
  }
}

/**
 * Updates the renderer of an existing layer on the map
 */
export function updateLayerRenderer(layerId: string, renderer: any): void {
  const mapElements = retrieveCanvasElements();

  mapElements.forEach((mapEl: MapElement) => {
    if (!mapEl || !mapEl.map) return;

    // Find the layer by ID
    const layer = mapEl.map.layers.find((l) => l.id === layerId);

    if (layer && layer.type === 'geojson') {
      // Update the renderer
      (layer as any).renderer = renderer;
    }
  });
}
