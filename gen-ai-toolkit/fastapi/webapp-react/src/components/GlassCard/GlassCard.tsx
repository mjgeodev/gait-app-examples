import React, { useEffect, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import {
  GlassCardContainer,
  GlassCardHeader,
  GlassCardHeaderTitle,
  GlassCardContent,
  GlassCardTable,
  GlassMaximizeButton,
  GlassCardHeaderActions,
  GlassLoadMoreContainer,
  GlassLoadMoreButton,
  GlassCardSkeleton,
  SkeletonLine,
  SkeletonTable,
  SkeletonTableRow
} from './StyledGlassCard';
import GlassDialog from '../GlassDialog/GlassDialog';
import Flippable from '../Flippable/Flippable';
import SymbologyColorPicker from '../SymbologyColorPicker/SymbologyColorPicker';
import FadeIn from '../FadeIn/FadeIn';
import { useConfig, useConfigContext } from '../../contexts/ConfigContext';
import { motion, AnimatePresence, useMotionValue } from 'motion/react';
import { Flex } from '@radix-ui/themes';
import { StyledGlassIconPopoverButton } from '../GlassIconPopover/StyledGlassIconPopover';
import { iconForType } from '../../utils/uiUtils';
import { updateLayerRenderer } from '../../utils/mapUtils';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

// Content schema for each type
type GlassCardContent =
  | { type: 'text'; value: string }
  | { type: 'table'; columns: string[]; rows: string[][]; message?: string }
  | { type: 'layer'; columns: string[]; rows: string[][]; message?: string }
  | { type: 'chart'; chartType: 'bar' | 'line' | 'pie'; data: any }
  | { type: 'map'; mapProps?: Record<string, any> }
  | { type: 'number'; value: number };

interface GlassCardProps {
  header: string;
  content: GlassCardContent;
  prompt?: string;
  layerId?: string;
  layerTitle?: string;
  handleClearLayer?: () => void;
  handleRenderLayer?: (config: any) => void;
}

const GlassCard: React.FC<
  GlassCardProps & {
    isHovered?: boolean;
    expanded?: boolean;
    stackSize?: number;
    activeGeoDocuments?: string[];
    setOpenDialogIdx?: (open: boolean) => void;
  }
> = ({
  header,
  content,
  prompt,
  layerId,
  layerTitle = '',
  isHovered,
  expanded,
  stackSize = 1,
  activeGeoDocuments,
  handleClearLayer,
  handleRenderLayer,
  setOpenDialogIdx
}) => {
  const { t } = useTranslation();
  const config = useConfig();
  const { updateLayerRenderer: updateConfigRenderer } = useConfigContext();
  const primaryField = config.layers?.[layerTitle]?.displayField;
  const layerAliases = config.layers?.[layerTitle]?.aliases;
  const globalAliases = config.globalAliases;
  // Global aliases take precedence over layer-specific aliases, but all are considered
  const aliases = {
    ...(layerAliases || {}),
    ...(globalAliases || {})
  };

  // e.g. total_count = Total Count
  const generateAliasFallback = (field: string): string => {
    return field.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase());
  };

  const [open, setOpen] = useState(false);
  const [flipped, setFlipped] = useState(false);
  const [flipReact, setFlipReact] = useState(false);
  const [isFlipping, setIsFlipping] = useState(false);
  const [disposed, setDisposed] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [copied, setCopied] = useState(false);

  // Get renderer from config for layer cards
  const layerRenderer = config.layers?.[layerTitle]?.renderer;
  const [originalLayerRenderer] = useState(layerRenderer);

  // Handle color change for symbology
  const handleSymbologyColorChange = useCallback(
    (color: number[]) => {
      if (!layerRenderer || !layerTitle) return;

      // Create updated renderer with new color
      const updatedRenderer = {
        ...layerRenderer,
        symbol: {
          ...layerRenderer.symbol,
          color: color
        }
      };

      updateConfigRenderer(layerTitle, updatedRenderer);

      // Update the actual layer on the map if it exists
      if (layerId) {
        updateLayerRenderer(layerId, updatedRenderer);
      }
    },
    [layerRenderer, layerTitle, layerId, updateConfigRenderer]
  );

  // Pagination state for large datasets
  const ROWS_PER_PAGE = 100;
  const [visibleRowCount, setVisibleRowCount] = useState(ROWS_PER_PAGE);

  // Determine if the card is in a stack by checking if isHovered or expanded is defined
  const inStack =
    typeof isHovered !== 'undefined' && typeof expanded !== 'undefined';

  // Only show scrollbar if not in stack or if stack is expanded
  const showScrollbar = !inStack || expanded;

  // Only allow flipping for expanded or non-stacked cards
  const canFlip = !inStack || expanded;

  // Maintain consistent card height throughout flip action
  const contentRef = React.useRef<HTMLDivElement>(null);
  const [contentHeight, setContentHeight] = React.useState<number | undefined>(
    undefined
  );
  useEffect(() => {
    if (contentRef.current) {
      setContentHeight(contentRef.current.offsetHeight);
    }
  }, []);

  useEffect(() => {
    setIsFlipping(true);

    // Change content mid-flip
    const contentTimer = setTimeout(() => {
      setFlipReact(flipped);
    }, 100);

    // Stop showing skeleton after full flip animation completes
    const skeletonTimer = setTimeout(() => {
      setIsFlipping(false);
    }, 200);

    return () => {
      clearTimeout(contentTimer);
      clearTimeout(skeletonTimer);
    };
  }, [flipped]);

  const cardBorder = useMotionValue('2px solid rgba(255, 255, 255, 0.18)');

  useEffect(() => {
    if (layerId && activeGeoDocuments && activeGeoDocuments.includes(layerId)) {
      cardBorder.set('2px solid rgb(112, 162, 178)');
    } else {
      cardBorder.set('2px solid rgba(255, 255, 255, 0.18)');
    }
  }, [layerId, activeGeoDocuments]);

  const handleBodyClick = (e: React.MouseEvent) => {
    // Prevent flipping if clicking card inside expanded dialog
    if (open) return;
    // Prevent flipping if clicking header or expand button
    if (!canFlip) return;
    // Prevent flipping if mid-flip
    if (flipReact !== flipped) return;
    // Prevent flipping if clicking on action buttons (they have their own handlers)
    if ((e.target as HTMLElement).closest('button')) return;

    if (isDragging) return;

    // Only trigger one flip at a time
    setFlipped((f) => !f);
  };

  const handleOpen = (willOpen: boolean) => {
    setOpen(willOpen);
    setOpenDialogIdx && setOpenDialogIdx(willOpen);
    // Reset visible row count when opening dialog
    if (willOpen) {
      setVisibleRowCount(ROWS_PER_PAGE);
    }
  };

  const handleDispose = () => {
    setDisposed(true);
    handleClearLayer && handleClearLayer();
  };

  const handleReRender = () => {
    handleRenderLayer && handleRenderLayer(config);
  };

  const renderContent = (inDialog: boolean = false) => {
    // Show skeleton loader during entire flip animation
    if (isFlipping) {
      return (
        <GlassCardContent
          $showScrollbar={showScrollbar}
          ref={contentRef}
          style={{
            minHeight: contentHeight ? contentHeight : 60
          }}
        >
          <GlassCardSkeleton>
            {content.type === 'table' || content.type === 'layer' ? (
              <SkeletonTable>
                <SkeletonTableRow>
                  <SkeletonLine $width="30%" />
                  <SkeletonLine $width="50%" />
                  <SkeletonLine $width="20%" />
                </SkeletonTableRow>
                <SkeletonTableRow>
                  <SkeletonLine $width="25%" />
                  <SkeletonLine $width="55%" />
                  <SkeletonLine $width="20%" />
                </SkeletonTableRow>
                <SkeletonTableRow>
                  <SkeletonLine $width="35%" />
                  <SkeletonLine $width="45%" />
                  <SkeletonLine $width="20%" />
                </SkeletonTableRow>
              </SkeletonTable>
            ) : (
              <>
                <SkeletonLine $width="90%" />
                <SkeletonLine $width="75%" />
                <SkeletonLine $width="85%" />
              </>
            )}
          </GlassCardSkeleton>
        </GlassCardContent>
      );
    }

    if (flipReact && prompt) {
      return (
        <GlassCardContent
          $showScrollbar={showScrollbar}
          ref={contentRef}
          style={{
            textAlign: 'left',
            minHeight: contentHeight ? contentHeight : 60,
            transition: 'height 0.3s',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}
        >
          <div
            style={{
              fontStyle: 'italic'
            }}
          >
            {prompt}
          </div>
          <div
            style={{
              marginTop: '0.5rem'
            }}
          >
            <Markdown remarkPlugins={[remarkGfm]}>
              {(content as any)?.message || ''}
            </Markdown>
          </div>
        </GlassCardContent>
      );
    }
    switch (content.type) {
      case 'text':
        return (
          <GlassCardContent $showScrollbar={showScrollbar} ref={contentRef}>
            <Markdown remarkPlugins={[remarkGfm]}>{content.value}</Markdown>
          </GlassCardContent>
        );
      case 'layer':
      case 'table':
        const primaryColumn =
          content.columns?.find((col) => col === primaryField) ||
          content.columns[0];
        const primaryColumnIdx = content.columns.findIndex(
          (col) => col === primaryField
        );
        const safePrimaryColumnIdx =
          primaryColumnIdx === -1 ? 0 : primaryColumnIdx;
        // Define a secondary column for display (if available)
        // Note: Currently commented out in render, kept for potential future use
        const secondaryColumn =
          primaryColumnIdx === -1
            ? content.columns?.[1]
            : primaryColumnIdx
            ? content.columns[primaryColumnIdx + 1]
            : content.columns?.[safePrimaryColumnIdx + 1];
        const secondaryColumnIdx = content.columns.findIndex(
          (col) => col === secondaryColumn
        );

        // Limit rows rendered initially for performance
        const rowsToRender = inDialog
          ? content.rows.slice(0, visibleRowCount)
          : content.rows.slice(0, Math.min(20, content.rows.length)); // Show max 20 in card preview
        const hasMoreRows = inDialog && visibleRowCount < content.rows.length;

        return (
          <GlassCardContent
            $showScrollbar={showScrollbar}
            $inDialog={inDialog}
            ref={contentRef}
          >
            <GlassCardTable $inDialog={inDialog}>
              <thead>
                <tr>
                  {inDialog ? (
                    content.columns.map((col, idx) => (
                      <th key={idx}>
                        {aliases?.[col] || generateAliasFallback(col)}
                      </th>
                    ))
                  ) : (
                    <>
                      <th>
                        {aliases?.[primaryColumn] ||
                          generateAliasFallback(primaryColumn)}
                      </th>
                      {secondaryColumn ? (
                        <th>
                          {aliases?.[secondaryColumn] ||
                            generateAliasFallback(secondaryColumn)}
                        </th>
                      ) : (
                        <></>
                      )}
                    </>
                  )}
                </tr>
              </thead>
              <tbody>
                {rowsToRender.map((row, rIdx) => (
                  <tr key={rIdx}>
                    {inDialog ? (
                      row.map((cell, cIdx) => <td key={cIdx}>{cell}</td>)
                    ) : (
                      <>
                        <td>
                          {row?.[primaryColumnIdx] ||
                            row?.[safePrimaryColumnIdx]}
                        </td>
                        {secondaryColumn ? (
                          <td>{row?.[secondaryColumnIdx] || ''}</td>
                        ) : (
                          <></>
                        )}
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </GlassCardTable>
            {hasMoreRows && (
              <GlassLoadMoreContainer>
                <GlassLoadMoreButton
                  onClick={(e) => {
                    e.stopPropagation();
                    handleLoadMore();
                  }}
                >
                  Load More ({content.rows.length - visibleRowCount} remaining)
                </GlassLoadMoreButton>
              </GlassLoadMoreContainer>
            )}
          </GlassCardContent>
        );
      case 'chart':
        return (
          <GlassCardContent $showScrollbar={showScrollbar} ref={contentRef}>
            [Chart: {content.chartType}]
          </GlassCardContent>
        );
      case 'number':
        return (
          <GlassCardContent
            $showScrollbar={showScrollbar}
            style={{ fontSize: '2.5rem', fontWeight: 700, textAlign: 'center' }}
            ref={contentRef}
          >
            {content.value.toLocaleString()}
          </GlassCardContent>
        );
      default:
        return null;
    }
  };

  const handleLoadMore = useCallback(() => {
    setVisibleRowCount((prev) => prev + ROWS_PER_PAGE);
  }, []);

  return (
    <AnimatePresence>
      {!disposed && (
        <motion.div
          initial={{ x: 0, opacity: 1 }}
          exit={{ x: -300, opacity: 0 }}
          transition={{ duration: 0.2, ease: 'easeInOut' }}
          style={{ width: '100%', touchAction: 'none', overflow: 'visible' }}
          drag={expanded ? 'x' : false}
          dragConstraints={{ left: 0, right: 0 }}
          dragTransition={{ bounceStiffness: 250, bounceDamping: 15 }}
          dragElastic={{ left: 0.4, right: 0.1 }}
          whileDrag={{ cursor: 'grabbing' }}
          layout
          onDragStart={() => {
            setIsDragging(true);
          }}
          onDragEnd={(_, info) => {
            setIsDragging(false);
            if (stackSize === 1 && info.offset.x < -150) {
              // threshold for left swipe
              handleDispose();
            }
          }}
        >
          <Flippable flipped={flipped}>
            <GlassCardContainer
              whileHover={{
                background: 'rgba(30, 40, 60, 0.55)',
                ...(expanded && stackSize == 1 ? { scale: 1.02 } : {})
              }}
              transition={{ duration: 0.2, ease: 'easeInOut' }}
              style={{
                background: 'rgba(30, 40, 60, 0.15)',
                position: 'relative',
                border: cardBorder,
                backdropFilter: 'blur(12px)',
                transition: 'border 0.3s, box-shadow 0.3s',
                cursor: canFlip ? 'pointer' : 'default'
              }}
              onClick={handleBodyClick}
            >
              <GlassCardHeader data-header>
                <GlassCardHeaderTitle>
                  <Flex align="center" gap="1rem">
                    {stackSize === 1 && !isFlipping ? (
                      <FadeIn>
                        <StyledGlassIconPopoverButton
                          disabled={!expanded || stackSize > 1}
                          variant="ghost"
                          radius="full"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDispose();
                          }}
                          title="clear"
                        >
                          {iconForType('erase')}
                        </StyledGlassIconPopoverButton>
                      </FadeIn>
                    ) : (
                      stackSize !== 1 && <>{iconForType(content.type)}</>
                    )}
                    {content.type === 'layer' &&
                    layerId &&
                    !isFlipping &&
                    (!activeGeoDocuments ||
                      !activeGeoDocuments.includes(layerId)) ? (
                      <FadeIn>
                        <StyledGlassIconPopoverButton
                          variant="ghost"
                          radius="full"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleReRender();
                          }}
                          title={t('card.actions.addToMap')}
                        >
                          {iconForType('add-to-map')}
                        </StyledGlassIconPopoverButton>
                      </FadeIn>
                    ) : (
                      <></>
                    )}
                  </Flex>
                  {(inStack ? isHovered || expanded : true) && (
                    <Flex align="center" gap="1rem">
                      {/* Symbology Color Picker - only for active layer cards with renderer */}
                      {content.type === 'layer' &&
                        layerId &&
                        activeGeoDocuments &&
                        activeGeoDocuments.includes(layerId) &&
                        layerRenderer &&
                        layerRenderer.symbol &&
                        !isFlipping && (
                          <FadeIn>
                            <SymbologyColorPicker
                              originalRenderer={originalLayerRenderer}
                              renderer={layerRenderer}
                              onColorChange={handleSymbologyColorChange}
                            />
                          </FadeIn>
                        )}

                      {/* Maximize or Copy Button */}
                      {!flipReact && !isFlipping ? (
                        <FadeIn>
                          <GlassMaximizeButton
                            aria-label={t('card.actions.expand')}
                            variant="ghost"
                            radius="full"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleOpen(true);
                            }}
                            title="maximize"
                          >
                            {iconForType('maximize')}
                          </GlassMaximizeButton>
                        </FadeIn>
                      ) : (
                        !isFlipping && (
                          <FadeIn>
                            <StyledGlassIconPopoverButton
                              variant="ghost"
                              radius="full"
                              onClick={(e) => {
                                e.stopPropagation();
                                if (prompt) {
                                  navigator.clipboard.writeText(prompt);
                                  setCopied(true);
                                  setTimeout(() => setCopied(false), 2000);
                                }
                              }}
                              title={t('card.actions.copy')}
                            >
                              {iconForType(
                                copied ? 'clipboard-check' : 'clipboard'
                              )}
                            </StyledGlassIconPopoverButton>
                          </FadeIn>
                        )
                      )}
                    </Flex>
                  )}
                </GlassCardHeaderTitle>
                <GlassCardHeaderActions></GlassCardHeaderActions>
              </GlassCardHeader>

              {renderContent()}
              {/* {!flipReact ? <GlassFlipIcon $flipped={flipReact} /> : <></>} */}
            </GlassCardContainer>
          </Flippable>
          <GlassDialog
            open={open}
            onOpenChange={handleOpen}
            title={header}
            type={content.type}
            maxWidth="90vw"
            minWidth={340}
          >
            <div
              style={{
                overflowY: 'auto',
                overflowX: 'hidden',
                maxHeight: '60vh'
              }}
              onClick={handleBodyClick}
            >
              {renderContent(true)}
            </div>
          </GlassDialog>
        </motion.div>
      )}
    </AnimatePresence>
  );
};

export default GlassCard;
