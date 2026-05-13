import React from 'react';
import { useTranslation } from 'react-i18next';
import logo from '../../assets/genaitoolkitlogo.svg';
import { useConfig } from '../../contexts/ConfigContext';
import {
  StyledHeaderLogoContainer,
  StyledHeaderLogoImage,
  StyledHeaderTitle
} from './StyledHeaderLogo';

const HeaderLogo: React.FC = () => {
  const { t } = useTranslation();
  const config = useConfig();

  return (
    <StyledHeaderLogoContainer>
      <StyledHeaderLogoImage
        src={config.header?.logo?.src ?? logo}
        alt={config.header?.logo?.alt ?? t('header.logo.alt')}
        $width={config.header?.logo?.width ?? 32}
      />
      <StyledHeaderTitle>{config.header?.title ?? ''}</StyledHeaderTitle>
    </StyledHeaderLogoContainer>
  );
};

export default HeaderLogo;
