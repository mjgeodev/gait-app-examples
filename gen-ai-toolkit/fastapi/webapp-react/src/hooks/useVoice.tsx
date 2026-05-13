import type { Dispatch, RefObject, SetStateAction } from 'react';
import i18n from '../i18n';

interface initSpeechOptions {
  autoSend: boolean;
  gracePeriod: number;
  lang?: string; // Language code (e.g., 'en-US', 'ar-SA')
}

interface initSpeechToTextProps {
  speechBtn: RefObject<HTMLButtonElement | null>;
  inputText: RefObject<HTMLInputElement | null>;
  sendButton: RefObject<HTMLButtonElement | null>;
  setIsListening: Dispatch<SetStateAction<boolean>>;
  setInput: Dispatch<SetStateAction<string>>;
  options?: initSpeechOptions;
}

const initSpeechToText = ({
  speechBtn,
  inputText,
  sendButton,
  setIsListening,
  setInput,
  options = { autoSend: false, gracePeriod: 1500, lang: 'en-US' }
}: initSpeechToTextProps) => {
  const { autoSend, gracePeriod, lang } = options;
  const speechRef = speechBtn?.current;
  const inputRef = inputText?.current;
  const sendRef = sendButton?.current;

  if (!speechRef || !inputRef || !sendRef) {
    return;
  }

  let SpeechRecognition =
    (window as any).SpeechRecognition ||
    (window as any).webkitSpeechRecognition;
  let SpeechRecognitionEvent =
    (window as any).SpeechRecognitionEvent ||
    (window as any).webkitSpeechRecognitionEvent;

  const originalPlaceholder =
    inputText?.current && inputText.current.placeholder;

  // Confirm Browser Support
  if (!SpeechRecognition || !SpeechRecognitionEvent) {
    console.error(i18n.t('console.browserNotSupported'));
    speechRef.style.visibility = 'hidden';
    return;
  }

  // Speech Recognition Config
  let recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.lang = lang || 'en-US';
  recognition.interimResults = true;

  let gracePeriodTimeout: ReturnType<typeof setTimeout> | undefined;
  let isListening = false;
  let finalTranscript: string[] = [];

  // Event Handling
  const activateVoice = () => {
    isListening = true;
    recognition.start();

    setInput('');
    inputRef.placeholder = 'Listening...';
    setIsListening(true);
  };

  const deactivateVoice = () => {
    isListening = false;
    recognition.stop();

    inputRef.placeholder = originalPlaceholder || '';
    setIsListening(false);
  };

  speechRef.onclick = () => {
    if (isListening) {
      deactivateVoice();
    } else {
      activateVoice();
    }
  };

  // When user is done speaking
  recognition.onend = () => {
    if (isListening) {
      clearTimeout(gracePeriodTimeout);

      // Set a grace period before Speech API determines user is finished speaking
      gracePeriodTimeout = setTimeout(() => {
        deactivateVoice();

        if (finalTranscript) {
          setInput(finalTranscript.join(' '));

          finalTranscript = [];

          if (autoSend) {
            sendRef.click();
          }
        }
      }, gracePeriod);

      // Restart recognition within the grace period
      recognition.start();
    }
  };

  // As speech segments are transcribed...
  recognition.onresult = (event: any) => {
    let transcript = '';
    let isFinal = false;
    for (let i = 0; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript;
      if (event.results?.[i]?.isFinal) {
        isFinal = true;
      }
    }

    if (transcript && isListening) {
      setInput(
        finalTranscript
          ? `${finalTranscript.join(' ')} ${transcript}`
          : transcript
      );

      if (isFinal) {
        finalTranscript.push(transcript);
      }
    }
  };
};

export function useVoice() {
  return {
    initSpeechToText
  };
}
