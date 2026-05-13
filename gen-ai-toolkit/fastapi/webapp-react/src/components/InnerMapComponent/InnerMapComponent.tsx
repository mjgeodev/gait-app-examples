import { Box } from '@radix-ui/themes';
import { type ComponentProps, type ComponentType } from 'react';

import {
  StyledInnerMapComponentContainer,
  StyledCard,
  StyledCardContent,
  StyledCardBorder
} from './StyledInnerMapComponent';
import { AnimatePresence, useTime, useTransform } from 'motion/react';

type InnerMapProps = ComponentProps<any> & {
  width?: number;
  height?: number;
  position?: string;
  displayOnHover?: boolean;
};

const InnerMapComponent = (
  Component: ComponentType | React.FC | React.FC<any>
) => {
  return (props: InnerMapProps) => {
    const { width, height, position, displayOnHover, loading } = props || {};

    const time = useTime();
    const rotateBorder = useTransform(time, [0, 1000], [0, 360], {
      clamp: false
    });
    const rotatingBg = useTransform(rotateBorder, (r) => {
      return `conic-gradient(from ${r}deg, #7ee8fa, #b4d4e1, #eec0c6, #b4d4e1, #7ee8fa)`;
    });

    let top, bottom, left, right;
    switch (position) {
      case 'bottom-center':
        bottom = '10px';
        left = '0px';
        right = '0px';
        break;
      case 'left':
        left = '12px';
        top = '84px';
        bottom = '12px';
        break;
      case 'top':
        top = '12px';
        left = '20px';
        right = '20px';
        break;
      default:
        (top = 'auto'), (bottom = 'auto'), (left = 'auto'), (right = 'auto');
        break;
    }

    return (
      <StyledInnerMapComponentContainer
        $top={top}
        $bottom={bottom}
        $left={left}
        $right={right}
      >
        <Box width={width} height={height}>
          <StyledCard $displayOnHover={displayOnHover} $loading={loading}>
            <StyledCardContent>
              <Component {...props} />
            </StyledCardContent>
          </StyledCard>
          <AnimatePresence>
            {loading ? (
              <StyledCardBorder
                key="border"
                $rotatingBg={rotatingBg}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{
                  type: 'tween',
                  duration: 0.5,
                  ease: 'linear'
                }}
                style={{
                  width: width,
                  height: height,
                  // @ts-ignore: Allow custom CSS variable
                  ['--rotatingBg' as any]: rotatingBg
                }}
              />
            ) : null}
          </AnimatePresence>
        </Box>
      </StyledInnerMapComponentContainer>
    );
  };
};

export default InnerMapComponent;
