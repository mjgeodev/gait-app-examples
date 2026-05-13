import React from 'react';
import styled from 'styled-components';

const PreviewContainer = styled.div`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
`;

interface SymbologyPreviewProps {
  renderer: any;
  size?: number;
}

const SymbologyPreview: React.FC<SymbologyPreviewProps> = ({
  renderer,
  size = 16
}) => {
  if (!renderer || !renderer.symbol) {
    return null;
  }

  const { symbol } = renderer;

  // Render preview based on symbol type
  const renderSymbol = () => {
    switch (symbol.type) {
      case 'simple-marker': {
        const color = symbol.color
          ? `rgba(${symbol.color.join(',')})`
          : 'rgba(255, 128, 0, 0.8)';
        const outlineColor = symbol.outline?.color
          ? Array.isArray(symbol.outline.color)
            ? `rgba(${symbol.outline.color.join(',')})`
            : symbol.outline.color
          : 'white';
        const outlineWidth = symbol.outline?.width || 1;

        return (
          <svg width={size} height={size} viewBox="0 0 20 20">
            <circle
              cx="10"
              cy="10"
              r="6"
              fill={color}
              stroke={outlineColor}
              strokeWidth={outlineWidth}
            />
          </svg>
        );
      }

      case 'simple-line': {
        const color = symbol.color
          ? `rgba(${symbol.color.join(',')})`
          : 'rgba(255, 128, 0, 1)';
        const width = symbol.width || 2;

        return (
          <svg width={size} height={size} viewBox="0 0 20 20">
            <line
              x1="2"
              y1="10"
              x2="18"
              y2="10"
              stroke={color}
              strokeWidth={width}
            />
          </svg>
        );
      }

      case 'simple-fill': {
        const color = symbol.color
          ? `rgba(${symbol.color.join(',')})`
          : 'rgba(255, 128, 0, 0.8)';
        const outlineColor = symbol.outline?.color
          ? Array.isArray(symbol.outline.color)
            ? `rgba(${symbol.outline.color.join(',')})`
            : symbol.outline.color
          : 'white';
        const outlineWidth = symbol.outline?.width || 1;

        return (
          <svg width={size} height={size} viewBox="0 0 20 20">
            <rect
              x="2"
              y="2"
              width="16"
              height="16"
              fill={color}
              stroke={outlineColor}
              strokeWidth={outlineWidth}
            />
          </svg>
        );
      }

      default:
        return (
          <svg width={size} height={size} viewBox="0 0 20 20">
            <circle cx="10" cy="10" r="6" fill="rgba(255, 128, 0, 0.8)" />
          </svg>
        );
    }
  };

  return <PreviewContainer>{renderSymbol()}</PreviewContainer>;
};

export default SymbologyPreview;
