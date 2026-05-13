import type { ReactNode } from 'react';
import { useState } from 'react';
import {
  StyledHeaderButtonContainer,
  StyledIconButton,
  StyledIconContainer
} from './StyledHeaderButton';
import { Popover, Tooltip } from '@radix-ui/themes';

export type HeaderButtonType = 'settings' | 'clear-all';

interface HeaderButtonProps {
  children: ReactNode;
  type?: HeaderButtonType;
  label: String;
  action?: Function;
  isTrigger?: boolean;
}

const spinVariants: Record<HeaderButtonType, any> = {
  settings: {
    rotate: [0, 360],
    transition: { duration: 0.7, ease: 'easeInOut' }
  },
  'clear-all': {
    rotate: [0, 30, -30, 0],
    transition: { duration: 0.7, ease: 'easeInOut' }
  }
};

const HeaderButton = ({
  type,
  label,
  children,
  action,
  isTrigger
}: HeaderButtonProps) => {
  const [animKey, setAnimKey] = useState(0);
  const [initAnimation, setInitAnimation] = useState(false);

  const handleClick = () => {
    setInitAnimation(true);
    setAnimKey((k) => k + 1); // force re-trigger animation
    action && action();
  };

  return (
    <Tooltip content={label}>
      <StyledHeaderButtonContainer
        whileHover={{ scale: 1.075 }}
        animate={type && initAnimation && spinVariants[type]}
        key={animKey}
      >
        {isTrigger ? (
          <Popover.Trigger>
            <StyledIconButton
              variant="soft"
              radius="full"
              style={{ cursor: 'pointer' }}
              onClick={handleClick}
            >
              <StyledIconContainer>{children}</StyledIconContainer>
            </StyledIconButton>
          </Popover.Trigger>
        ) : (
          <StyledIconButton
            variant="soft"
            radius="full"
            style={{ cursor: 'pointer' }}
            onClick={handleClick}
          >
            <StyledIconContainer>{children}</StyledIconContainer>
          </StyledIconButton>
        )}
      </StyledHeaderButtonContainer>
    </Tooltip>
  );
};

export default HeaderButton;
