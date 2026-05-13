import { IconButton } from '@radix-ui/themes';
import { FlipHorizontal2 } from 'lucide-react';
import { motion } from 'motion/react';
import styled from 'styled-components';

export const GlassCardContainer = styled(motion.div)<{
  $showScrollbar?: boolean;
}>`
  backdrop-filter: blur(12px) saturate(160%);
  transition: background 0.3s, backdrop-filter 0.3s ease;
  -webkit-backdrop-filter: blur(12px) saturate(160%);
  border-radius: 18px;
  color: #e6eaf3;
  margin-bottom: 18px;
  padding: 20px 15px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 250px;
  max-width: 100%;
  overflow: hidden;
  user-select: none;
`;

export const GlassCardHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 1.15rem;
  font-weight: 600;
  letter-spacing: 0.01em;
  margin-bottom: 8px;
  color: #f5f7fa;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  width: 100%;
  min-height: 19px;
`;
export const GlassCardHeaderTitle = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: space-between;
  width: 100%;
`;

export const GlassCardHeaderActions = styled.div`
  // justify-self: flex-end;
`;

export const GlassCardContent = styled.div<{
  $showScrollbar?: boolean;
  $inDialog?: boolean;
}>`
  font-size: 1rem;
  color: #e6eaf3;
  word-break: break-word;
  overflow-x: ${({ $inDialog }) => ($inDialog ? 'auto' : 'hidden')};
  overflow-y: ${({ $showScrollbar }) => ($showScrollbar ? 'auto' : 'hidden')};

  height: ${({ $inDialog }) => ($inDialog ? '60vh' : 'auto')};
`;

export const GlassCardTable = styled.table<{ $inDialog?: boolean }>`
  width: ${({ $inDialog }) => ($inDialog ? 'auto' : '100%')};
  min-width: ${({ $inDialog }) => ($inDialog ? '100%' : 'auto')};
  border-collapse: collapse;
  color: #e6eaf3;
  table-layout: ${({ $inDialog }) => ($inDialog ? 'auto' : 'fixed')};
  th,
  td {
    padding: 8px 12px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    text-align: left;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  th {
    font-weight: 600;
    opacity: 0.85;
  }
`;

export const GlassMaximizeButton = styled(IconButton)`
  background: rgba(34, 39, 48, 0.5);
  cursor: pointer;
  transition: background 0.18s, box-shadow 0.22s cubic-bezier(0.4, 0, 0.2, 1),
    border-color 0.18s, color 0.18s;
  box-shadow: 0 0 0 0px #7ee8fa00;
  &:hover {
    box-shadow: 0 0 0 2px #7ee8fa55;
  }
`;

export const GlassFlipIcon = styled(FlipHorizontal2)<{ $flipped?: boolean }>`
  width: 16px;
  height: 16px;
  position: absolute;
  left: ${({ $flipped }) => ($flipped ? '12px' : 'auto')};
  right: ${({ $flipped }) => ($flipped ? 'auto' : '12px')};
  bottom: 10px;
  color: rgba(245, 247, 250, 0.8);
`;

export const GlassLoadMoreContainer = styled.div`
  text-align: center;
  padding: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  position: sticky;
  bottom: 0;
  left: 0;
  right: 0;
`;

export const GlassLoadMoreButton = styled.button`
  background: rgba(112, 162, 255, 0.2);
  border: 1px solid rgba(112, 162, 255, 0.4);
  border-radius: 8px;
  padding: 8px 16px;
  color: #e6eaf3;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;

  &:hover {
    background: rgba(112, 162, 255, 0.3);
    box-shadow: 0 2px 8px rgba(112, 162, 255, 0.15);
  }

  &:active {
    background: rgba(112, 162, 255, 0.4);
    transform: translateY(1px);
  }
`;

export const GlassCardSkeleton = styled.div`
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 8px 0;
`;

export const SkeletonLine = styled.div<{ $width?: string }>`
  height: 16px;
  width: ${({ $width }) => $width || '100%'};
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.05) 0%,
    rgba(255, 255, 255, 0.12) 50%,
    rgba(255, 255, 255, 0.05) 100%
  );
  background-size: 200% 100%;
  border-radius: 4px;
  animation: shimmer 1.5s infinite;

  @keyframes shimmer {
    0% {
      background-position: -200% 0;
    }
    100% {
      background-position: 200% 0;
    }
  }
`;

export const SkeletonTable = styled.div`
  display: flex;
  flex-direction: column;
  gap: 8px;
`;

export const SkeletonTableRow = styled.div`
  display: flex;
  gap: 12px;
  align-items: center;
`;
