import { useTranslation } from 'react-i18next';
import { useAuth } from '../../hooks/useAuth';
import { portalLabel } from '../../utils/uiUtils';
import {
  LoginContainer,
  LoginCard,
  LoginHeader,
  LoginTitle,
  LoginSubtitle,
  LoginErrorMessage,
  LoginErrorText,
  SignInButton,
  LoginInfoSection,
  LoginInfoText,
  LoadingSpinner,
  PortalList,
  PortalListLabel,
  PortalButton
} from './StyledLogin';

const Login = () => {
  const { t } = useTranslation();
  const { signIn, error, isLoading, portals } = useAuth();

  if (isLoading) {
    return (
      <LoginContainer>
        <LoginCard>
          <LoadingSpinner />
          <LoginTitle>{t('login.loading')}</LoginTitle>
          <LoginSubtitle>{t('login.initializing')}</LoginSubtitle>
        </LoginCard>
      </LoginContainer>
    );
  }

  return (
    <LoginContainer>
      <LoginCard>
        <LoginHeader>
          <LoginTitle>{t('login.title')}</LoginTitle>
          <LoginSubtitle></LoginSubtitle>
        </LoginHeader>

        {error && (
          <LoginErrorMessage>
            <LoginErrorText>{error}</LoginErrorText>
          </LoginErrorMessage>
        )}

        {portals.length === 0 ? (
          <LoginErrorMessage>
            <LoginErrorText>{t('login.noPortals')}</LoginErrorText>
          </LoginErrorMessage>
        ) : portals.length === 1 ? (
          <SignInButton onClick={() => signIn(portals[0])} disabled={isLoading}>
            {t('login.signInButton')}
          </SignInButton>
        ) : (
          <PortalList>
            <PortalListLabel>{t('login.signInButton')}</PortalListLabel>
            {portals.map((portal) => (
              <PortalButton
                key={portal.portalUrl}
                onClick={() => signIn(portal)}
                disabled={isLoading}
              >
                {portalLabel(portal.portalUrl)}
              </PortalButton>
            ))}
          </PortalList>
        )}

        <LoginInfoSection>
          <LoginInfoText>{t('login.info')}</LoginInfoText>
        </LoginInfoSection>
      </LoginCard>
    </LoginContainer>
  );
};

export default Login;
