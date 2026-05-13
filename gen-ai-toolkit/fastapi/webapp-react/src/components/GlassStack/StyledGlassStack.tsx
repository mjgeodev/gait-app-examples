import { Button } from '@radix-ui/themes';
import styled, { css } from 'styled-components';

export const GlassStackCardWrapper = styled.div<{
  $isHovered: boolean;
  $offsetPx?: number;
  $expanded: boolean;
}>`
  ${({ $expanded, $offsetPx }) =>
    $expanded
      ? `
    position: static;
    top: unset;
    left: unset;
    width: 100%;
    margin-bottom: 4px;
    z-index: 1;
  `
      : `
    position: absolute;
    top: ${$offsetPx ?? 0}px;
    left: 0px;
    width: 100%;
    z-index: 1;
  `}
  transition: top 0.3s, left 0.25s, filter 0.25s, z-index 0.25s, margin-bottom 0.3s, opacity 0.3s, transform 0.35s cubic-bezier(0.4, 0, 0.2, 1) 0.15s,
    box-shadow 0.35s cubic-bezier(0.4, 0, 0.2, 1) 0.15s;
  filter: none;
  opacity: ${({ $isHovered, $expanded }) =>
    $expanded || $isHovered ? 1 : 0.85};
  cursor: ${({ $expanded }) => ($expanded ? 'default' : 'pointer')};
  pointer-events: auto;
  transform: ${({ $isHovered, $expanded }) =>
    $expanded || $isHovered ? 'scale(1.04)' : 'scale(1)'};
  &:not(:last-child) {
    overflow: hidden;
    height: ${({ $isHovered, $expanded }) =>
      $expanded || $isHovered ? 'auto' : '48px'};
  }
  ${({ $isHovered, $expanded }) =>
    ($isHovered || $expanded) &&
    css`
      filter: none;
      opacity: 1;
      height: auto;
      z-index: 20;
      left: 0px;
      transform: scale(1.04);
    `}
`;

export const GlassStackContainer = styled.div<{
  $expanded: boolean;
  $count: number;
}>`
  position: relative;
  width: 275px;
  // min-height: 80px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  height: ${({ $expanded, $count }) =>
    $expanded ? 'auto' : `${$count * 80}px`};
  transition: height 0.3s;
`;

export const GlassCollapseButton = styled(Button)`
  align-self: center;
  margin-bottom: 10px;
  position: sticky;
  top: 0;
  z-index: 100;
  cursor: pointer;
  background: rgba(30, 40, 60, 0.35) !important;
  backdrop-filter: blur(12px) saturate(160%);
  -webkit-backdrop-filter: blur(12px) saturate(160%);
  border: 1.5px solid rgba(255, 255, 255, 0.18) !important;
  color: #e6eaf3 !important;
  transition: background 0.18s, box-shadow 0.18s, border-color 0.18s;
  &:hover {
    background: rgba(30, 40, 60, 0.65) !important;
    box-shadow: 0 4px 16px 0 rgba(31, 38, 135, 0.22) !important;
    border-color: #7ee8fa !important;
    color: #fff !important;
  }
`;
