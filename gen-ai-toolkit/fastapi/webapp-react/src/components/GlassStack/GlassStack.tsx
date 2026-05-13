import React, {
  useState,
  useRef,
  useLayoutEffect,
  useCallback,
  useMemo,
  type ReactNode
} from 'react';
import {
  GlassStackContainer,
  GlassStackCardWrapper,
  GlassCollapseButton
} from './StyledGlassStack';
import { FoldVertical } from 'lucide-react';

interface GlassStackProps {
  children: ReactNode;
  activeGeoDocuments?: string[];
}

const COLLAPSED_CARD_HEIGHT = 48;

const GlassStack: React.FC<GlassStackProps> = ({
  children,
  activeGeoDocuments
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [openDialogIdx, setOpenDialogIdx] = useState<number | null>(null);
  const [hoveredHeight, setHoveredHeight] = useState(COLLAPSED_CARD_HEIGHT);
  const heightCache = useRef<{ [idx: number]: number }>({});
  const childArray = useMemo(
    () => React.Children.toArray(children),
    [children]
  );
  const [expanded, setExpanded] = useState(
    childArray.length === 1 ? true : false
  );
  const cardRefs = useRef<(HTMLDivElement | null)[]>([]);

  // Reset heightCache on child change
  // Unsure if I want to keep this, since card order will never change
  // useEffect(() => {
  //   heightCache.current = {};
  // }, [childArray.length]);

  const [totalHeight, setTotalHeight] = useState<string | undefined>(undefined);

  // Get the height of all cards in stack combined, regardless of stack state
  const getTotalHeight = useCallback(() => {
    // Offset of last card + height of last card = total height
    const lastIdx = childArray.length - 1;
    const lastCardOffset = getOffsetPx(lastIdx);
    const lastCardHeight =
      heightCache.current?.[lastIdx] ||
      cardRefs.current[lastIdx]?.offsetHeight ||
      COLLAPSED_CARD_HEIGHT;
    const newHeight = expanded
      ? undefined // Let it grow naturally when expanded
      : `${lastCardOffset + lastCardHeight}px`;
    return newHeight;
  }, [expanded, childArray.length, hoveredIdx]);

  // Measure hovered card's height and cache it
  useLayoutEffect(() => {
    if (hoveredIdx !== null && cardRefs.current[hoveredIdx]) {
      const measured = cardRefs.current[hoveredIdx]!.offsetHeight;
      if (measured && heightCache.current[hoveredIdx] !== measured) {
        heightCache.current[hoveredIdx] = measured;
      }
      setHoveredHeight(
        heightCache.current[hoveredIdx] || measured || COLLAPSED_CARD_HEIGHT
      );
    } else {
      setHoveredHeight(COLLAPSED_CARD_HEIGHT);
    }
    const totalHeight = getTotalHeight();
    setTotalHeight(totalHeight);
  }, [hoveredIdx, expanded, getTotalHeight, childArray.length]);

  // Helper to calculate offset in px for each card
  const getOffsetPx = useCallback(
    (idx: number) => {
      if (hoveredIdx !== null && idx > hoveredIdx) {
        const extra =
          (heightCache.current[hoveredIdx] || hoveredHeight) -
          COLLAPSED_CARD_HEIGHT;
        return idx * COLLAPSED_CARD_HEIGHT + extra;
      }
      return idx * COLLAPSED_CARD_HEIGHT;
    },
    [hoveredHeight, hoveredIdx]
  );

  // Helper to track which card is open in the dialog
  const setOpenCardIdx = (idx: number | null) => {
    return (open: boolean) => {
      if (!open) {
        setOpenDialogIdx(null);
        return;
      }
      setOpenDialogIdx(idx);
    };
  };

  const toggleExpand = (expand: boolean) => {
    if (openDialogIdx !== null) return;
    setExpanded(expand);
  };

  const handleExpandStack = useCallback(() => {
    if (!expanded && !openDialogIdx) {
      toggleExpand(true);
    }
  }, [expanded, openDialogIdx]);

  const handleCollapseStack = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.stopPropagation();
    toggleExpand(false);
  };

  return (
    <GlassStackContainer
      $expanded={expanded}
      $count={childArray.length}
      style={{
        ...(totalHeight ? { height: totalHeight } : {}),
        cursor: !expanded ? 'pointer' : 'default'
      }}
      onClick={handleExpandStack}
    >
      {expanded && childArray.length > 1 && (
        <GlassCollapseButton
          variant="ghost"
          radius="full"
          onClick={handleCollapseStack}
        >
          <FoldVertical size="16" />
          Collapse
        </GlassCollapseButton>
      )}
      {childArray.map((child, idx) => (
        <GlassStackCardWrapper
          key={idx}
          $isHovered={hoveredIdx === idx}
          $expanded={expanded}
          ref={(el) => {
            cardRefs.current[idx] = el;
          }}
          $offsetPx={childArray.length > 1 ? getOffsetPx(idx) : 0}
          onMouseEnter={() => childArray.length > 1 && setHoveredIdx(idx)}
          onMouseLeave={() =>
            childArray.length > 1 && !openDialogIdx && setHoveredIdx(null)
          }
        >
          {React.isValidElement(child)
            ? React.cloneElement(child as React.ReactElement<any>, {
                isHovered: hoveredIdx === idx,
                expanded,
                stackSize: childArray.length,
                activeGeoDocuments,
                setOpenDialogIdx: setOpenCardIdx(idx)
              })
            : child}
        </GlassStackCardWrapper>
      ))}
    </GlassStackContainer>
  );
};

export default GlassStack;
