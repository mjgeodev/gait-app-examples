import React from 'react';
import { motion, type MotionProps } from 'motion/react';

interface FadeInProps
  extends Omit<MotionProps, 'initial' | 'animate' | 'exit'> {
  children: React.ReactNode;
  duration?: number;
  delay?: number;
  ease?: string | number[];
}

const FadeIn: React.FC<FadeInProps> = ({
  children,
  duration = 0.25,
  delay = 0,
  ease = 'easeInOut',
  ...motionProps
}) => {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration, delay, ease: ease as any }}
      style={{ display: 'inline-flex' }}
      {...motionProps}
    >
      {children}
    </motion.div>
  );
};

export default FadeIn;
