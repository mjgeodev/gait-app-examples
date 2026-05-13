import { useCallback, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { v4 as uuidv4 } from 'uuid';
import GlassCard from '../components/GlassCard/GlassCard';
import GlassStack from '../components/GlassStack/GlassStack';
import { useConfigContext } from '../contexts/ConfigContext';
import { useAuthenticatedFetch } from './useAuthenticatedFetch';
import type { MapElement } from '../types/app-types';
import type {
  FEL,
  GenAiChatResponse,
  GetChatResponse,
  GenAiResponse,
  GeoDocuments
} from '../types/genai-types';
import {
  clearLayer,
  renderGeoJsonToMap,
  retrieveActiveCanvas
} from '../utils/mapUtils';

/**
 * Hook encompassing GenAI functionality
 */
export function useGenAI() {
  const { t } = useTranslation();
  const { updateLayerRenderer } = useConfigContext();
  const authenticatedFetch = useAuthenticatedFetch();
  const [sessionId, setSessionId] = useState<string | null>(null);

  /* Send request to GenAI Toolkit's /chat endpoint */
  const fetchGenAiResponse = async (
    prompt: string,
    baseUrl: string = '',
    kbName: string = '',
    graphName: string = ''
  ): Promise<GenAiChatResponse> => {
    const base = baseUrl
      ? baseUrl.endsWith('/')
        ? baseUrl
        : `${baseUrl}/`
      : baseUrl;

    // New KB-scoped URL: /{kb}/chat/{graph}?prompt=...
    // Legacy fallback (no KB): /chat?prompt=...
    // If KB is set but graph is missing, the request cannot be routed.
    let chatPath: string;
    if (kbName && graphName) {
      chatPath = `${encodeURIComponent(kbName)}/chat/${encodeURIComponent(graphName)}`;
    } else if (!kbName && !graphName) {
      chatPath = 'chat';
    } else {
      throw new Error(t('errors.graphRequired'));
    }

    try {
      const response = await authenticatedFetch(
        `${base}${chatPath}?prompt=${encodeURIComponent(prompt)}`,
        {
          method: 'GET',
          headers: {
            ...(sessionId ? { 'X-Session-Id': sessionId } : {})
          }
        }
      );

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const body = await response.json();

      // Normalise: new schema wraps in { content, headers }, legacy is flat.
      let chatResponse: GenAiChatResponse;
      if (body.content && typeof body.content === 'object' && 'message' in body.content) {
        const wrapped = body as GetChatResponse;
        chatResponse = wrapped.content;

        // Session ID from response body (new schema)
        const bodySessionId = wrapped.headers?.['X-Session-Id'];
        if (bodySessionId && bodySessionId !== sessionId) {
          setSessionId(bodySessionId);
        }
      } else {
        chatResponse = body as GenAiChatResponse;

        // Session ID from HTTP headers (legacy schema)
        const headerSessionId = response.headers.get('X-Session-Id');
        if (headerSessionId && headerSessionId !== sessionId) {
          setSessionId(headerSessionId);
        }
      }

      return chatResponse;
    } catch (error) {
      console.error('Error fetching GenAI response:', error);
      throw error;
    }
  };

  const fetchGenAiFelGeoJson = async (
    fel: FEL,
    baseUrl: string = '',
    kbName: string = ''
  ) => {
    const base = baseUrl
      ? baseUrl.endsWith('/')
        ? baseUrl
        : `${baseUrl}/`
      : baseUrl;

    // New KB-scoped URL: /{kb}/fel_geo
    // Fallback (no KB): /fel_geo
    const felPath = kbName
      ? `${encodeURIComponent(kbName)}/fel_geo`
      : 'fel_geo';

    try {
      const response = await authenticatedFetch(`${base}${felPath}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(sessionId ? { 'X-Session-Id': sessionId } : {})
        },
        body: JSON.stringify(fel)
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Error fetching GenAI response:', error);
      throw error;
    }
  };

  /* Prepare Translated Response from /chat */
  const prepareChatResponse = async (
    response: GenAiChatResponse,
    baseUrl: string,
    kbName: string = ''
  ) => {
      const translatedResponse: GenAiResponse = {
        data: null,
        dtype: null
      };
      const responseDtype = response?.data?.type;

      try {
        switch (responseDtype) {
          case 'fel':
          case 'fel1':
          case 'fel2': {
            // Normalise fel1/fel2 to the fel schema expected by /fel_geo
            let felData: FEL;
            if (responseDtype === 'fel1') {
              felData = {
                type: 'fel',
                layer1: response.data.layer,
                where1: response.data.where ?? '',
                layer2: '',
                where2: '',
                relation: '',
                distance: 0,
                unit: ''
              };
            } else {
              felData = { ...response.data, type: 'fel' };
            }
            const felResponse = await fetchGenAiFelGeoJson(
              felData,
              baseUrl,
              kbName
            );
            translatedResponse.dtype = 'geojson';
            translatedResponse.data = felResponse.geo_json;
            translatedResponse.meta = felResponse.layer_name;
            translatedResponse.message = felResponse.message;
            break;
          }
          case 'table': {
            const chatTable = response?.data;
            const translatedTable: any = [];

            chatTable.body.forEach((row: any[]) => {
              const newRow: any = {};
              row.forEach((value, idx) => {
                const column: string = chatTable.head[idx];
                newRow[column] = value;
              });
              translatedTable.push(newRow);
            });

            translatedResponse.dtype = responseDtype;
            translatedResponse.data = translatedTable;
            translatedResponse.message = response.message;
            break;
          }

          case undefined:
          case null:
          default:
            translatedResponse.dtype = 'text';
            translatedResponse.data = response.message;
            break;
        }
      } catch (err) {
        console.error(
          `Error translating /chat response for type: ${responseDtype}`
        );
      }

      return translatedResponse;
  };

  /* Render Glass Cards from GenAI Response */
  const renderResponse = useCallback(
    (
      prompt: string,
      response: GenAiResponse,
      mapEl: MapElement | null,
      config?: any,
      setGeoDocuments?: React.Dispatch<React.SetStateAction<GeoDocuments>>,
      setActiveGeoDocuments?: React.Dispatch<React.SetStateAction<string[]>>
    ) => {
      const { data, dtype, meta, message } = response;

      try {
        if (dtype === 'table' && Array.isArray(data)) {
          const columns = Object.keys(data[0]);
          const rows = data.map((item) =>
            columns.map((column) => item[column])
          );

          return (
            <GlassStack>
              <GlassCard
                header={t('card.headers.dataTable')}
                content={{ type: 'table', columns, rows, message }}
                prompt={prompt}
                layerTitle={meta}
              />
            </GlassStack>
          );
        }

        if (mapEl && dtype === 'geojson') {
          const layerId = uuidv4();
          const layerTitle = meta;

          if (!data.features || data.features.length === 0) {
            return (
              <GlassStack>
                <GlassCard
                  header={t('card.headers.noFeatures')}
                  content={{
                    type: 'text',
                    value: t('card.messages.noFeatures')
                  }}
                  prompt={prompt}
                />
              </GlassStack>
            );
          }

          const columns = Object.keys(data.features[0]?.properties || {});
          const rows = data.features.map((feat: any) =>
            columns.map((column) => feat.properties[column])
          );

          // Handler functions
          const handleRenderLayer = (config: any) => {
            const activeCanvas = retrieveActiveCanvas();
            renderGeoJsonToMap(
              data,
              layerTitle,
              activeCanvas,
              layerId,
              config,
              updateLayerRenderer
            ).then((geojsonLayer) => {
              if (setGeoDocuments && geojsonLayer) {
                let replacedLayerId: string | null = null;

                // Remove any existing layers with the same name and add new layer
                setGeoDocuments((docs) => {
                  const filteredDocs = Object.entries(docs).reduce(
                    (acc, [id, doc]) => {
                      if (doc.name !== layerTitle) {
                        acc[id] = doc;
                      } else {
                        replacedLayerId = id;
                      }
                      return acc;
                    },
                    {} as GeoDocuments
                  );
                  return {
                    ...filteredDocs,
                    [layerId]: { name: layerTitle, layer: geojsonLayer }
                  };
                });

                // Update active documents list
                setActiveGeoDocuments?.((current) => {
                  if (replacedLayerId) {
                    // Replace the old layer ID with the new one
                    return current.map((id) =>
                      id === replacedLayerId ? layerId : id
                    );
                  } else {
                    // Add new layer to the list
                    return [...current, layerId];
                  }
                });
              }
            });
          };

          const handleClearLayer = () => {
            clearLayer(layerId);
            if (setGeoDocuments) {
              setGeoDocuments((docs) => {
                const filteredDocs = { ...docs };
                delete filteredDocs[layerId];
                return filteredDocs;
              });

              setActiveGeoDocuments?.((current) =>
                current.filter((id) => id !== layerId)
              );
            }
          };

          // Render the layer on initial render
          handleRenderLayer(config);

          return (
            <GlassStack>
              <GlassCard
                header={layerTitle}
                content={{ type: 'layer', columns, rows, message }}
                prompt={prompt}
                handleClearLayer={handleClearLayer}
                handleRenderLayer={handleRenderLayer}
                layerId={layerId}
                layerTitle={layerTitle}
              />
            </GlassStack>
          );
        }

        if (dtype === 'text') {
          return (
            <GlassStack>
              <GlassCard
                header={prompt}
                content={{ type: 'text', value: data }}
                prompt={prompt}
              />
            </GlassStack>
          );
        }

        throw new Error(`Unsupported response type: ${dtype}`);
      } catch (error) {
        console.error(t('errors.renderResponse'), error);
        return (
          <GlassStack>
            <GlassCard
              header={t('card.headers.error')}
              content={{
                type: 'text',
                value: t('card.messages.error', { error })
              }}
              prompt={prompt}
            />
          </GlassStack>
        );
      }
    },
    [t, updateLayerRenderer]
  );

  return {
    fetchGenAiResponse,
    fetchGenAiFelGeoJson,
    prepareChatResponse,
    renderResponse
  };
}
