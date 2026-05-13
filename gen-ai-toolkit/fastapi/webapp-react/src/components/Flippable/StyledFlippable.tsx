import styled from 'styled-components';

export const StyledFlippableContainer = styled.div`
  width: 100%;
  height: 100%;
  perspective: 1000px;
  display: inline-block;
`;

export const StyledFlipper = styled.div<{
  $flipped: boolean;
}>`
  transition: transform 0.6s cubic-bezier(0.4, 0.2, 0.2, 1);
  transform: ${({ $flipped }) =>
    $flipped ? 'rotateY(180deg)' : 'rotateY(0deg)'};
`;

export const StyledFlipperContent = styled.div<{ $isFlipping: boolean }>`
  width: 100%;
  height: 100%;
  transition: filter 0.25s cubic-bezier(0.4, 0.2, 0.2, 1);
  filter: ${({ $isFlipping }) => ($isFlipping ? 'blur(2px)' : 'none')};
  backdrop-filter: blur(12px) saturate(160%);
  border-radius: 18px;
`;
