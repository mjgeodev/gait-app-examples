import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Popover } from '@radix-ui/themes';
import SymbologyPreview from '../SymbologyPreview/SymbologyPreview';
import { StyledGlassIconPopoverButton } from '../GlassIconPopover/StyledGlassIconPopover';
import {
  PopoverContent,
  ColorGrid,
  ColorSwatch,
  Label
} from './StyledSymbologyColorPicker';

interface SymbologyColorPickerProps {
  originalRenderer: any;
  renderer: any;
  onColorChange: (color: number[]) => void;
}

// Curated palette for high contrast with default orange [255, 144, 0, 1]
const DEFAULT_PRESET_COLORS = [
  [73, 126, 140, 1.0],   // Blue
  [180, 212, 225, 1.0],  // Light Gray
  [220, 50, 50, 1.0],    // Red
  [255, 215, 0, 1.0],    // Gold
  [50, 205, 50, 1.0],    // Lime Green
];

const SymbologyColorPicker: React.FC<SymbologyColorPickerProps> = ({
  originalRenderer,
  renderer,
  onColorChange
}) => {
  const { t } = useTranslation();
  const [currentRenderer, setCurrentRenderer] = useState(renderer);
  const currentColor = currentRenderer?.symbol?.color;
  const originalColor = originalRenderer?.symbol?.color || [255, 128, 0, 0.8];

  // Update currentRenderer when renderer prop changes
  useEffect(() => {
    setCurrentRenderer(renderer);
  }, [renderer]);

  // Build preset colors array with the layer's original color as the first option
  const PRESET_COLORS = [originalColor, ...DEFAULT_PRESET_COLORS];

  const handleColorSelect = (color: number[]) => {
    const newRenderer = {
      ...currentRenderer,
      symbol: {
        ...currentRenderer.symbol,
        color: color
      }
    };
    setCurrentRenderer(newRenderer);
    onColorChange(color);
  };

  const rgbaToString = (color: number[]) => {
    return `rgba(${color[0]}, ${color[1]}, ${color[2]}, ${color[3] || 1})`;
  };

  const colorsMatch = (c1: number[], c2: number[]) => {
    return (
      c1[0] === c2[0] && c1[1] === c2[1] && c1[2] === c2[2] && c1[3] === c2[3]
    );
  };

  return (
    <Popover.Root>
      <Popover.Trigger>
        <StyledGlassIconPopoverButton
          variant="ghost"
          radius="full"
          title={t('card.actions.changeColor')}
          onClick={(e: React.MouseEvent) => e.stopPropagation()}
        >
          <SymbologyPreview renderer={currentRenderer} size={24} />
        </StyledGlassIconPopoverButton>
      </Popover.Trigger>
      <PopoverContent
        side="bottom"
        align="center"
        onClick={(e: React.MouseEvent) => e.stopPropagation()}
      >
        <Label>Select Color</Label>
        <ColorGrid>
          {PRESET_COLORS.map((color, index) => (
            <ColorSwatch
              key={index}
              $color={rgbaToString(color)}
              $selected={colorsMatch(currentColor, color)}
              onClick={() => handleColorSelect(color)}
              type="button"
            />
          ))}
        </ColorGrid>
      </PopoverContent>
    </Popover.Root>
  );
};

export default SymbologyColorPicker;
