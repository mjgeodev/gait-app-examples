import { Popover, TextField } from '@radix-ui/themes';
import { useTranslation } from 'react-i18next';
import HeaderButton from './HeaderButton';
import { iconForType } from '../../utils/uiUtils';
import {
  StyledShareButton,
  StyledShareButtonPopoverContent
} from './StyledHeaderButton';
import { useState } from 'react';

interface ShareButtonProps {
  handleShare: () => void;
}

const ShareButton = ({ handleShare }: ShareButtonProps) => {
  const { t } = useTranslation();
  const [shareEmail, setShareEmail] = useState('');

  const validateEmail = () => {
    if (shareEmail.trim().length > 0) {
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      return emailRegex.test(shareEmail);
    }
    return false;
  };

  return (
    <Popover.Root>
      <HeaderButton label={t('header.buttons.share')} isTrigger>
        {iconForType('share')}
      </HeaderButton>
      <StyledShareButtonPopoverContent width="300px">
        <TextField.Root
          value={shareEmail}
          onInput={(e: any) => setShareEmail(e.target.value)}
          placeholder={t('share.placeholder')}
        ></TextField.Root>
        <StyledShareButton
          size="1"
          variant="ghost"
          onClick={() => handleShare()}
          disabled={!validateEmail()}
        >
          {t('share.button')}
        </StyledShareButton>
      </StyledShareButtonPopoverContent>
    </Popover.Root>
  );
};

export default ShareButton;
