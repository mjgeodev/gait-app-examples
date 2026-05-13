import styled from 'styled-components';
import { useTranslation } from 'react-i18next';
import HeaderButton from '../HeaderButton/HeaderButton';
import { iconForType } from '../../utils/uiUtils';
import ShareButton from '../HeaderButton/ShareButton';
import { useAuth } from '../../hooks/useAuth';

const StyledHeaderOptions = styled.div`
  display: flex;
  flex: 1;
  justify-content: flex-end;
  gap: 0.75rem;
  height: 100%;
  overflow: hidden;
`;

const HeaderOptions: React.FC<{
  view: 'map' | 'scene';
  handleViewToggle: (scene: boolean) => void;
  handleClearAll: () => void;
  handleShare: () => void;
  handleOpenSettings: (open: boolean) => void;
}> = ({
  view,
  handleViewToggle,
  handleClearAll,
  handleShare,
  handleOpenSettings
}) => {
  const { t } = useTranslation();
  const { authDisabled, isAuthenticated, signOut, user } = useAuth();

  return (
    <StyledHeaderOptions>
      <HeaderButton
        label={t('header.buttons.toggle3D')}
        action={handleViewToggle}
      >
        {iconForType(view === 'scene' ? 'map' : 'scene')}
      </HeaderButton>
      <HeaderButton
        label={t('header.buttons.clearAll')}
        action={handleClearAll}
        type="clear-all"
      >
        {iconForType('clear-all')}
      </HeaderButton>
      <ShareButton handleShare={handleShare} />
      <HeaderButton
        label={t('header.buttons.settings')}
        action={handleOpenSettings}
        type="settings"
      >
        {iconForType('settings')}
      </HeaderButton>
      {!authDisabled && isAuthenticated && (
        <HeaderButton
          label={user?.fullName ? `${t('header.buttons.signOut')} (${user.fullName})` : t('header.buttons.signOut')}
          action={signOut}
        >
          {iconForType('sign-out')}
        </HeaderButton>
      )}
    </StyledHeaderOptions>
  );
};

export default HeaderOptions;
