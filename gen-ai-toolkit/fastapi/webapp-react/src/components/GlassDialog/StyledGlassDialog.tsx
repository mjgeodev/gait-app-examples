import styled from 'styled-components';
import * as Dialog from '@radix-ui/react-dialog';
import { IconButton } from '@radix-ui/themes';

export const GlassDialogOverlay = styled(Dialog.Overlay)`
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(1px);
  position: fixed;
  inset: 0;
  z-index: 1000;
  animation: fadeIn 0.25s;
  @keyframes fadeIn {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }
`;

export const GlassDialogTitle = styled(Dialog.Title)`
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
`;

export const GlassDialogContent = styled(Dialog.Content)`
  background: rgba(28, 32, 42, 0.8);
  backdrop-filter: blur(8px);

  border-radius: 18px;
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: #e6eaf3;
  padding: 20px 28px 28px 28px;
  z-index: 1001;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
  animation: dialogPopIn 0.25s cubic-bezier(0.4, 0.2, 0.2, 1);
  @keyframes dialogPopIn {
    from {
      opacity: 0;
      transform: translate(-50%, -48%) scale(0.98);
    }
    to {
      opacity: 1;
      transform: translate(-50%, -50%) scale(1);
    }
  }

  scrollbar-color: #4e889b transparent;
  scrollbar-width: thin;
`;

export const GlassDialogCloseButton = styled(IconButton)`
  position: absolute;
  right: 16px;
  top: 16px;
  background: rgba(30, 40, 60, 0.7);
  color: #e6eaf3;
  border: none;
  border-radius: 8px;
  padding: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background 0.18s;
  &:hover {
    background: rgba(60, 80, 120, 0.55);
  }
`;
