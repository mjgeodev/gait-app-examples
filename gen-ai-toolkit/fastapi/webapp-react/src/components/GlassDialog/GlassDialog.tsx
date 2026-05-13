import * as Dialog from '@radix-ui/react-dialog';
import { VisuallyHidden } from '@radix-ui/themes';
import { useTranslation } from 'react-i18next';
import { X } from 'lucide-react';
import type { ReactNode } from 'react';
import {
  GlassDialogOverlay,
  GlassDialogContent,
  GlassDialogCloseButton,
  GlassDialogTitle
} from './StyledGlassDialog';
import { iconForType, type GlassCardType } from '../../utils/uiUtils';

interface GlassDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title?: string;
  description?: string;
  type?: GlassCardType;
  children: ReactNode;
  width?: number | string;
  maxWidth?: number | string;
  minWidth?: number | string;
}

const GlassDialog = ({
  open,
  onOpenChange,
  title,
  description,
  type,
  children,
  maxWidth = '90vw',
  minWidth = 320
}: GlassDialogProps) => {
  const { t } = useTranslation();

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <GlassDialogOverlay />
        <GlassDialogContent
          style={{
            maxWidth,
            minWidth,
            maxHeight: '72vh', // Prevent overflow
            overflow: 'auto' // Enable scrolling if needed
          }}
        >
          {title && (
            <GlassDialogTitle>
              {iconForType(type, 22)}
              {title}
            </GlassDialogTitle>
          )}
          <VisuallyHidden asChild>
            <Dialog.Description>
              {description || title || ''}
            </Dialog.Description>
          </VisuallyHidden>
          <Dialog.Close asChild>
            <GlassDialogCloseButton aria-label={t('dialog.close')}>
              <X size={20} />
            </GlassDialogCloseButton>
          </Dialog.Close>
          {children}
        </GlassDialogContent>
      </Dialog.Portal>
    </Dialog.Root>
  );
};

export default GlassDialog;
