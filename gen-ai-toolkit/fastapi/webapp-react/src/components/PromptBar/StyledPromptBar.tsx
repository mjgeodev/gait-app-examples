import { Button, TextField } from '@radix-ui/themes';
import { motion } from 'motion/react';
import styled from 'styled-components';

export const StyledPromptBarContainer = styled(motion.div)`
  display: flex;
  align-items: center;
  gap: 5px;
  flex: 33.3%;
  justify-content: center;
`;

export const StyledSparklesButton = styled(Button).attrs({
  variant: 'soft',
  size: '1',
  radius: 'full'
})`
  cursor: pointer;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(30, 40, 60, 0.35);
  box-shadow: 0 2px 8px 0 rgba(31, 38, 135, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.1);
  transition: box-shadow 0.18s, background 0.18s;
  &:hover {
    background: rgba(60, 80, 120, 0.55);
    box-shadow: 0 4px 16px 0 rgba(31, 38, 135, 0.18);
    svg {
      filter: drop-shadow(0 0 4px #7ee8fa55);
      transform: scale(1.1);
    }
  }
  svg {
    background: linear-gradient(135deg, #7ee8fa 0%, #eec0c6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-fill-color: transparent;
    color: #7ee8fa;
    transition: filter 0.18s, transform 0.18s;
  }
`;

export const StyledMicButton = styled.button<{
  $active: boolean;
  $loading?: boolean;
}>`
  background: transparent;
  border: none;
  border-radius: 50%;
  padding: 6px;
  margin-left: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: ${({ $loading }) => ($loading ? 'default' : 'pointer')};
  transition: background 0.2s, box-shadow 0.2s;
  box-shadow: 0 2px 8px 0 rgba(31, 38, 135, 0.1);
  position: relative;
  overflow: visible;
  pointer-events: ${({ $loading }) => ($loading ? 'none' : 'auto')};
  &:hover {
    background: rgba(60, 80, 120, 0.55);
    box-shadow: 0 4px 16px 0 rgba(31, 38, 135, 0.18);
    svg {
      filter: drop-shadow(0 0 4px #7ee8fa55);
      transform: scale(1.05) rotate(-4deg);
    }
    &::after {
      content: '';
      position: absolute;
      left: 50%;
      top: 50%;
      width: 32px;
      height: 32px;
      transform: translate(-50%, -50%) scale(1);
      border-radius: 50%;
      background: radial-gradient(
        rgba(126, 232, 250, 0.10) 60%,
        transparent 100%
      );
      opacity: 1;
      pointer-events: none;
      animation: micPulse 0.7s cubic-bezier(0.4, 0, 0.2, 1);
    }
  }
  svg {
    background: linear-gradient(135deg, #7ee8fa 0%, #eec0c6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-fill-color: transparent;
    color: #7ee8fa; /* fallback */
    transition: transform 0.18s cubic-bezier(0.4, 0, 0.2, 1), filter 0.18s;
  }
  ${({ $active }) =>
    $active &&
    `
      background: rgba(60, 80, 120, 0.55);
      box-shadow: 0 4px 16px 0 rgba(31, 38, 135, 0.18);
      svg {
        filter: drop-shadow(0 0 4px #7ee8fa55);
        transform: scale(1.05) rotate(-4deg);
      }
      &::after {
        content: '';
        position: absolute;
        left: 50%;
        top: 50%;
        width: 32px;
        height: 32px;
        transform: translate(-50%, -50%) scale(1);
        border-radius: 50%;
        background: radial-gradient(
          rgba(126, 232, 250, 0.10) 60%,
          transparent 100%
        );
        opacity: 1;
        pointer-events: none;
        animation: micPulse 0.7s cubic-bezier(0.4, 0, 0.2, 1);
        animation-iteration-count: infinite;
      }
    `}
  @keyframes micPulse {
    0% {
      opacity: 0.7;
      transform: translate(-50%, -50%) scale(0.8);
    }
    80% {
      opacity: 0.2;
      transform: translate(-50%, -50%) scale(1.1);
    }
    100% {
      opacity: 0;
      transform: translate(-50%, -50%) scale(1.2);
    }
    }
  }
`;

export const StyledTextFieldContainer = styled.div`
  position: relative;
  flex: 1;
  min-width: 0;
  max-width: 620px;
`;

interface StyledTextFieldBorderProps {
  $borderWidth: number;
}
export const StyledTextFieldBorder = styled(
  motion.div
)<StyledTextFieldBorderProps>`
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  pointer-events: none;
  z-index: 1;
  border: ${({ $borderWidth }) => `${$borderWidth}px solid transparent;`}
  background: none;
  box-sizing: border-box;
  border-radius: 12px;
  overflow: hidden;
`;

export const StyledTextField = styled(TextField.Root)`
  input {
    background: none;
    font-size: 1rem;
    font-family: inherit;
    color: #fff;
    transition: color 0.2s;
    color: #7ee8fa;
    -webkit-text-fill-color: #7ee8fa;
    caret-color: #eec0c6;
  }
`;

export const ThinkingPlaceholder = styled.div`
  position: absolute;
  left: 8px;
  top: 50%;
  transform: translateY(-50%);
  pointer-events: none;
  display: flex;
  gap: 1px;
  color: rgba(126, 232, 250, 0.75);
`;
