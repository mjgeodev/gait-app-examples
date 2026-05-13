import styled from 'styled-components';
import InnerMapComponent from '../InnerMapComponent/InnerMapComponent';
import React from 'react';
import type { Ref } from 'react';
import { motion } from 'motion/react';

const StyledSidebarContainer = styled.div`
  display: flex;
  flex-direction: column;
  // gap: 8px;
  align-items: stretch;
  padding: 20px 12px;
`;

const SideBar: React.FC<{
  children: React.ReactNode;
  ref?: Ref<HTMLDivElement>;
}> = ({ ref, children }) => {
  return (
    <StyledSidebarContainer ref={ref}>
      {React.Children.toArray(children).map((child) => (
        <motion.div
          key={(child as React.ReactElement).key}
          initial={{ opacity: 0, y: -200 }}
          animate={{ opacity: 1, y: 0 }}
          layout
          layoutDependency={children}
          transition={{
            layout: { type: 'spring', bounce: 0.3 },
            default: { ease: 'easeInOut', duration: 0.3 }
          }}
        >
          {child}
        </motion.div>
      ))}
    </StyledSidebarContainer>
  );
};

export default InnerMapComponent(SideBar);
