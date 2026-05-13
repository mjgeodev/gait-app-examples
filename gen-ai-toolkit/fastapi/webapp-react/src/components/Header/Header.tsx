import styled from 'styled-components';
import InnerMapComponent from '../InnerMapComponent/InnerMapComponent';
import HeaderLogo from '../HeaderLogo/HeaderLogo';
import HeaderOptions from '../HeaderOptions/HeaderOptions';

const StyledPromptBarContainer = styled.div`
  display: flex;
  flex-direction: row;
  width: 100%;
  overflow-y: hidden;
`;

const Header: React.FC<{
  handleViewToggle: (scene: boolean) => void;
  handleClearAll: () => void;
  handleShare: () => void;
  handleOpenSettings: (open: boolean) => void;
  view: 'map' | 'scene';
  children: React.ReactNode;
}> = ({
  handleViewToggle,
  handleClearAll,
  handleShare,
  handleOpenSettings,
  view,
  children
}) => {
  return (
    <StyledPromptBarContainer>
      <HeaderLogo />
      {children}
      <HeaderOptions
        view={view}
        handleViewToggle={handleViewToggle}
        handleClearAll={handleClearAll}
        handleShare={handleShare}
        handleOpenSettings={handleOpenSettings}
      />
    </StyledPromptBarContainer>
  );
};

export default InnerMapComponent(Header);
