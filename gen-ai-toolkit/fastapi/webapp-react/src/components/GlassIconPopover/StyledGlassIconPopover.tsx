import { IconButton } from '@radix-ui/themes';
import styled from 'styled-components';

export const StyledGlassIconPopoverButton = styled(IconButton)`
  cursor: pointer;

  transition: background 0.2s;

  &:hover {
    background: #7ee8fa55;
  }
`;
