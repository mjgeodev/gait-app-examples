import styled from 'styled-components';
import { Popover } from '@radix-ui/themes';

export const PopoverContent = styled(Popover.Content)`
  background: rgba(28, 32, 42, 0.95);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 1rem;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
`;

export const ColorGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 8px;
  margin-bottom: 1rem;
`;

export const ColorSwatch = styled.button<{
  $color: string;
  $selected: boolean;
}>`
  width: 32px;
  height: 32px;
  border-radius: 6px;
  background-color: ${(props) => props.$color};
  border: ${(props) =>
    props.$selected
      ? '2px solid #7ee8fa'
      : '2px solid rgba(255, 255, 255, 0.2)'};
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: ${(props) =>
    props.$selected ? '0 0 8px rgba(126, 232, 250, 0.5)' : 'none'};

  &:hover {
    transform: scale(1.1);
    border-color: #7ee8fa;
  }
`;

export const Label = styled.div`
  font-size: 0.85rem;
  color: rgba(245, 247, 250, 0.7);
  margin-bottom: 0.5rem;
  font-weight: 500;
`;
