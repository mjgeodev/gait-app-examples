import { Button, IconButton, Popover } from '@radix-ui/themes';
import { motion } from 'motion/react';
import styled from 'styled-components';

export const StyledHeaderButtonContainer = styled(motion.div)``;

export const StyledIconButton = styled(IconButton)`
  background: rgba(43, 43, 43, 0.8);
`;

export const StyledIconContainer = styled(motion.div)`
  display: flex;
  background: linear-gradient(135deg, #7ee8fa 0%, #eec0c6 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  text-fill-color: transparent;
  color: #7ee8fa; /* fallback */
`;

export const StyledShareButtonPopoverContent = styled(Popover.Content)`
  background: rgba(28, 32, 42, 0.8);
  backdrop-filter: blur(4px);
  margin: 10px;

  display: flex;
  flex-direction: column;
  gap: 1rem;

  border-radius: 18px;
  color: #e6eaf3;
  padding: 20px 16px;
`;

export const StyledShareButton = styled(Button)`
  align-self: flex-end;
  cursor: pointer;
  border: 1px solid rgba(255, 255, 255, 0.1);
  margin-right: 0px;
`;
