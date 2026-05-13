import { Mic, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import {
  StyledPromptBarContainer,
  StyledMicButton,
  StyledTextField,
  StyledSparklesButton,
  StyledTextFieldContainer,
  ThinkingPlaceholder
} from './StyledPromptBar';
import { useEffect, useRef, useState } from 'react';
import { useConfig } from '../../contexts/ConfigContext';
import { motion } from 'motion/react';
import { useVoice } from '../../hooks/useVoice';

// Animated Kanban Icon to give a "waveform" appearance to indicate thinking/loading
const AnimatedKanban = () => {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ overflow: 'visible', transform: 'scaleY(-1)' }}
    >
      <defs>
        <linearGradient
          id="kanban-gradient"
          x1="0%"
          y1="0%"
          x2="100%"
          y2="100%"
        >
          <stop offset="0%" stopColor="#7ee8fa" />
          <stop offset="75%" stopColor="#eec0c6" />
        </linearGradient>
      </defs>

      {/* First bar - medium height */}
      <motion.rect
        x="5"
        y="3"
        width="3"
        rx="1"
        fill="url(#kanban-gradient)"
        initial={{ height: 11 }}
        animate={{
          height: [11, 17, 9, 15, 12, 19, 11]
        }}
        transition={{
          duration: 2.3,
          repeat: Infinity,
          ease: 'easeInOut'
        }}
      />

      {/* Second bar - shortest */}
      <motion.rect
        x="10.5"
        y="3"
        width="3"
        rx="1"
        fill="url(#kanban-gradient)"
        initial={{ height: 7 }}
        animate={{
          height: [7, 12, 8, 15, 8, 11, 7]
        }}
        transition={{
          duration: 1.9,
          repeat: Infinity,
          ease: 'easeInOut',
          delay: 0.4
        }}
      />

      {/* Third bar - tallest */}
      <motion.rect
        x="16"
        y="3"
        width="3"
        rx="1"
        fill="url(#kanban-gradient)"
        initial={{ height: 16 }}
        animate={{
          height: [16, 13, 19, 14, 20, 15, 16]
        }}
        transition={{
          duration: 2.1,
          repeat: Infinity,
          ease: 'easeInOut',
          delay: 0.6
        }}
      />
    </svg>
  );
};

type PromptBarProps = {
  onSearch: (input: string) => void;
  loading?: boolean;
  disabled?: boolean;
};

const PromptBar = ({ onSearch, loading = false, disabled = false }: PromptBarProps) => {
  const { t } = useTranslation();
  const config = useConfig();
  const [currInput, setCurrInput] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);

  const blocked = loading || disabled;

  const voiceButton = useRef<HTMLButtonElement>(null);
  const sendButton = useRef<HTMLButtonElement>(null);
  const inputText = useRef<HTMLInputElement>(null);
  const { initSpeechToText } = useVoice();

  useEffect(() => {
    if (voiceButton.current && inputText.current && sendButton.current) {
      initSpeechToText({
        speechBtn: voiceButton,
        inputText: inputText,
        sendButton: sendButton,
        setIsListening,
        setInput: setCurrInput,
        options: {
          autoSend: config.speechRecognition.autoSend,
          gracePeriod: config.speechRecognition.gracePeriodMs,
          lang: config.speechRecognition.language
        }
      });
    }
  }, []);

  const handleSearch = (input: string) => {
    if (!input.trim()) return;

    onSearch(input);
    setHistory((prev) => [...prev, input]);
    setHistoryIndex(-1);
    setCurrInput('');
  };

  const handleInputChange = (e: any) => {
    if (blocked) return;
    setCurrInput(e.target.value);
    setHistoryIndex(-1);
  };

  const handleEnterKey = (e: any) => {
    if (blocked) return;
    if (e.nativeEvent?.inputType === 'insertLineBreak' || e.key === 'Enter') {
      handleSearch(e.target.value);
      return;
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (blocked) return;

    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (history.length === 0) return;

      const newIndex =
        historyIndex === -1
          ? history.length - 1
          : Math.max(0, historyIndex - 1);

      setHistoryIndex(newIndex);
      setCurrInput(history[newIndex]);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (historyIndex === -1) return;

      const newIndex = historyIndex + 1;

      if (newIndex >= history.length) {
        setHistoryIndex(-1);
        setCurrInput('');
      } else {
        setHistoryIndex(newIndex);
        setCurrInput(history[newIndex]);
      }
    }
  };

  return (
    <StyledPromptBarContainer
      initial={{ opacity: 0, filter: 'blur(8px)' }}
      animate={{ scaleX: 1, opacity: 1, filter: 'blur(0px)' }}
      transition={{
        delay: 0.75,
        duration: 0.3,
        type: 'tween'
      }}
    >
      <StyledMicButton
        aria-label={
          loading
            ? t('promptBar.ariaLabel.loading')
            : t('promptBar.ariaLabel.voiceInput')
        }
        ref={voiceButton}
        $active={isListening}
        $loading={loading}
      >
        {loading ? <AnimatedKanban /> : <Mic size={18} />}
      </StyledMicButton>
      <StyledTextFieldContainer>
        <StyledTextField
          placeholder={
            loading
              ? ''
              : config.header.placeholder || t('promptBar.placeholder')
          }
          onInput={handleInputChange}
          onKeyDown={(e) => {
            handleKeyDown(e);
            handleEnterKey(e);
          }}
          value={currInput}
          ref={inputText}
          type="text"
          disabled={blocked}
        ></StyledTextField>
        {loading && !currInput && (
          <ThinkingPlaceholder>
            <span>{t('promptBar.thinking')}</span>
          </ThinkingPlaceholder>
        )}
      </StyledTextFieldContainer>

      <StyledSparklesButton
        aria-label="Search"
        onClick={() => handleSearch(currInput)}
        ref={sendButton}
      >
        <Sparkles size={18} />
      </StyledSparklesButton>
    </StyledPromptBarContainer>
  );
};

export default PromptBar;
