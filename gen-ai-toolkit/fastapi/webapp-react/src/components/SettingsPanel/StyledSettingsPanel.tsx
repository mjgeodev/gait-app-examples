import styled from 'styled-components';

export const StyledSettingsPanelContainer = styled.div`
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 320px;

  p {
    color: rgba(245, 247, 250, 0.5);
    font-size: 0.85rem;
  }

  /* Radix Select trigger */
  .rt-SelectTrigger {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: rgba(245, 247, 250, 0.9);
    padding: 0.5rem 0.75rem;

    &:hover {
      border-color: rgba(255, 255, 255, 0.3);
    }
  }
`;

/* Radix Select dropdown (portalled to body) */
export const selectContentStyles: React.CSSProperties = {
  zIndex: 1100,
  background: 'rgba(28, 32, 42, 0.95)',
  backdropFilter: 'blur(12px)',
  border: '1px solid rgba(255, 255, 255, 0.12)',
};
