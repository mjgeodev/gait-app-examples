import { Card } from '@radix-ui/themes';
import { motion } from 'motion/react';
import styled, { css } from 'styled-components';

const StyledInnerMapComponentContainer = styled.div<{
  $top?: string;
  $bottom?: string;
  $left?: string;
  $right?: string;
}>`
  position: absolute;
  z-index: 1000;
  display: flex;
  justify-content: center;
  top: ${(props) => props.$top || 'auto'};
  bottom: ${(props) => props.$bottom || 'auto'};
  left: ${(props) => props.$left || 'auto'};
  right: ${(props) => props.$right || 'auto'};
`;

interface StyledCardProps {
  $displayOnHover?: boolean;
  $loading?: boolean;
}

const StyledCard = styled(Card)<StyledCardProps>`
  width: 100%;
  height: 100%;
  position: relative;
  border-radius: 18px;
  overflow: hidden;
  --card-border-width: 0px;

  // Sidebar specific padding adjustment to reduce scrollbar intrusion
  ${({ $displayOnHover }) =>
    $displayOnHover
      ? css`
          padding-left: 0;
          scrollbar-color: transparent transparent;
          transition: scrollbar-color 0.4s;
          padding-top: 0px;
        `
      : ''}

  &::before {
    --card-border-width: 1px;
    content: '';
    position: absolute;
    inset: 0;
    z-index: 0;
    background: rgba(30, 40, 60, 0.35);
    box-shadow: 0 8px 32px 0 rgba(39, 39, 45, 0.18);
    backdrop-filter: blur(12px) saturate(160%);
    -webkit-backdrop-filter: blur(12px) saturate(160%);
    border-radius: 18px;
    border: 1.5px solid rgba(255, 255, 255, 0.18);
    transition: opacity 0.4s cubic-bezier(0.4, 0, 0.2, 1), visibility 0.4s;
    opacity: ${({ $displayOnHover }) => ($displayOnHover ? 0 : 1)};
    visibility: ${({ $displayOnHover }) =>
      $displayOnHover ? 'hidden' : 'visible'};
    pointer-events: none;
    box-sizing: border-box;
  }

  ${({ $displayOnHover }) =>
    $displayOnHover &&
    `
        ${StyledInnerMapComponentContainer}:hover & {
          scrollbar-color: #4e889b transparent;
        }
        ${StyledInnerMapComponentContainer}:hover &::before {
          // opacity: 1; // Disabling background of sidebar for now
          visibility: visible;
        }
      `}

  > * {
    position: relative;
    z-index: 1;
  }
`;

interface StyledCardBorderProps {
  $rotatingBg?: any;
}

const StyledCardBorder = styled(motion.div)<StyledCardBorderProps>`
  overflow: hidden;
  display: inline;
  &&::after,
  &&::before {
    content: '';
    position: absolute;

    // Center the element identically with the card
    top: 50%;
    left: 50%;
    translate: -50% -50%;
    width: calc(100% - 2px);
    height: calc(100% - 2px);

    // Style the border
    border-radius: 18px;
    z-index: 1;
    padding: 4px; /* Border thickness */
    background-image: var(--rotatingBg);
    -webkit-mask: linear-gradient(#fff 0 0) content-box,
      linear-gradient(#fff 0 0) border-box;
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    box-shadow: 0 0 15px rgba(126, 232, 250, 0.4),
      0 0 30px rgba(238, 192, 198, 0.2);
    filter: brightness(1.1);

    pointer-events: none;
  }
`;

const StyledCardContent = styled.div`
  width: 100%;
  height: 100%;
  max-height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  position: relative;
  direction: rtl; /* Move scrollbar to the left */
  scrollbar-width: thin;

  > * {
    direction: ltr; /* Keep content in normal reading order */
  }
`;

export {
  StyledInnerMapComponentContainer,
  StyledCard,
  StyledCardBorder,
  StyledCardContent
};
