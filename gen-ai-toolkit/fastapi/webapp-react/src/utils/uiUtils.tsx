import {
  Sheet,
  AlignLeft,
  BarChart3,
  Map,
  FileDigit,
  Globe,
  Sparkles,
  MapPinPlus,
  Settings,
  BrushCleaning,
  Maximize2,
  X,
  Rotate3d,
  Share,
  ClipboardCopy,
  ClipboardCheck,
  LogOut
} from 'lucide-react';

export type GlassCardType =
  | 'text'
  | 'table'
  | 'layer'
  | 'chart'
  | 'map'
  | 'number'
  | 'prompt'
  | 'add-to-map'
  | 'settings'
  | 'clear-all'
  | 'maximize'
  | 'erase'
  | 'scene'
  | 'share'
  | 'clipboard'
  | 'clipboard-check'
  | 'sign-out';

export const iconForType = (
  type: GlassCardType | undefined,
  size: number = 18
) => {
  // const color = '#7ee8fa';
  // const color = '#f5f7fa';
  const color = 'rgba(245, 247, 250, 0.8)';
  const iconArgs = {
    color,
    size
  };

  switch (type) {
    case 'text':
      return <AlignLeft {...iconArgs} />;
    case 'table':
      return <Sheet {...iconArgs} />;
    case 'layer':
      return <Globe {...iconArgs} />;
    case 'chart':
      return <BarChart3 {...iconArgs} />;
    case 'map':
      return <Map {...iconArgs} />;
    case 'number':
      return <FileDigit {...iconArgs} />;
    case 'prompt':
      return <Sparkles {...iconArgs} />;
    case 'add-to-map':
      return <MapPinPlus {...iconArgs} />;
    case 'settings':
      return <Settings {...iconArgs} />;
    case 'clear-all':
      return <BrushCleaning {...iconArgs} />;
    case 'maximize':
      return <Maximize2 {...iconArgs} />;
    case 'erase':
      return <X {...iconArgs} />;
    case 'scene':
      return <Rotate3d {...iconArgs} />;
    case 'share':
      return <Share {...iconArgs} />;
    case 'clipboard':
      return <ClipboardCopy {...iconArgs} />;
    case 'clipboard-check':
      return <ClipboardCheck {...iconArgs} />;
    case 'sign-out':
      return <LogOut {...iconArgs} />;
    default:
      return null;
  }
};

/**
 * Derive a short display label from a portal URL.
 * e.g. "https://xom-mapx.esriemcs.com/portal" → "xom-mapx.esriemcs.com"
 */
export function portalLabel(portalUrl: string): string {
  try {
    return new URL(portalUrl).hostname;
  } catch {
    return portalUrl;
  }
}
