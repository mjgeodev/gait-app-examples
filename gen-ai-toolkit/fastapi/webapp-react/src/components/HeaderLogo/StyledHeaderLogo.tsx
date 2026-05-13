import styled from 'styled-components';

export const StyledHeaderLogoContainer = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  user-select: none;
  flex: 1;
`;

export const StyledHeaderLogoImage = styled.img<{
  $width?: string;
}>`
  width: ${({ $width }) => ($width ? `${$width}px` : '32px')};
  height: 32px;
`;

export const StyledHeaderTitle = styled.span`
  font-family: 'Plus Jakarta Sans', 'Sora', 'Inter', 'Segoe UI', Arial,
    sans-serif;
  font-size: 1.15rem;
  font-weight: 700;
  letter-spacing: 1px;
  background: linear-gradient(90deg, #7ee8fa 0%, #eec0c6 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  transition: background 0.4s;
  white-space: nowrap; // Prevents wrapping
`;
