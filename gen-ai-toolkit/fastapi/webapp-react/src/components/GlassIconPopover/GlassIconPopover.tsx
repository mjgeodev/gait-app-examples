import { Button, Inset, Popover } from '@radix-ui/themes';
import { X } from 'lucide-react';

import type { ReactNode } from 'react';
import { StyledGlassIconPopoverButton } from './StyledGlassIconPopover';

interface GlassIconPopoverProps {
  onDispose?: () => void;
  disabled?: boolean;
  children?: ReactNode;
}

const GlassIconPopover = ({
  onDispose,
  disabled,
  children
}: GlassIconPopoverProps) => {
  return (
    <Popover.Root>
      <Popover.Trigger style={{ pointerEvents: disabled ? 'none' : 'inherit' }}>
        <StyledGlassIconPopoverButton
          variant="ghost"
          radius="full"
          style={{ cursor: 'pointer' }}
        >
          {children}
        </StyledGlassIconPopoverButton>
      </Popover.Trigger>
      <Popover.Content size="1" side="top" align="center">
        <Inset>
          <Button
            variant="soft"
            onClick={onDispose}
            style={{ cursor: 'pointer' }}
          >
            <X size="16" />
            Clear
          </Button>
        </Inset>
      </Popover.Content>
    </Popover.Root>
  );
};

export default GlassIconPopover;
