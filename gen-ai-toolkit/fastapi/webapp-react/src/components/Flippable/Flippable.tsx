import React, { useEffect, useRef, useState, type ReactNode } from 'react';
import {
  StyledFlippableContainer,
  StyledFlipper,
  StyledFlipperContent
} from './StyledFlippable';

interface FlippableProps {
  flipped: boolean;
  children: ReactNode;
  className?: string;
  style?: React.CSSProperties;
}

const Flippable: React.FC<FlippableProps> = ({
  flipped,
  children,
  className = '',
  style = {}
}) => {
  const [isFlipping, setIsFlipping] = useState(false);
  const prevFlipped = useRef(flipped);
  const flipperContent = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (prevFlipped.current !== flipped) {
      setIsFlipping(true);
      const timer = setTimeout(() => setIsFlipping(false), 200); // match blur transition duration
      prevFlipped.current = flipped;
      return () => clearTimeout(timer);
    }
  }, [flipped]);

  // Only flip the inner-content mid-flip to minimize what user sees
  useEffect(() => {
    if (!isFlipping && flipperContent.current) {
      setTimeout(() => {
        if (flipperContent.current) {
          flipperContent.current.style.transform = flipped
            ? 'rotateY(180deg)'
            : 'none';
        }
      }, 200);
    }
  }, [isFlipping, flipped]);

  return (
    <StyledFlippableContainer style={style} className={className}>
      <StyledFlipper $flipped={flipped}>
        <StyledFlipperContent ref={flipperContent} $isFlipping={isFlipping}>
          {children}
        </StyledFlipperContent>
      </StyledFlipper>
    </StyledFlippableContainer>
  );
};

export default Flippable;
