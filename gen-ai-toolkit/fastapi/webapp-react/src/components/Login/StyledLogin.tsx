import styled, { keyframes } from 'styled-components';

export const LoginContainer = styled.div`
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #1a1d23 0%, #2c3443 100%);
  padding: 20px;
`;

export const LoginCard = styled.div`
  background: #181c24;
  border-radius: 18px;
  padding: 40px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
  max-width: 400px;
  width: 100%;
  text-align: center;
`;

export const LoginHeader = styled.div`
  margin-bottom: 8px;
`;

export const LoginTitle = styled.h1`
  color: #fff;
  margin-bottom: 10px;
  font-size: 28px;
  font-weight: 600;
`;

export const LoginSubtitle = styled.p`
  color: #999;
  margin-bottom: 30px;
  line-height: 1.5;
`;

export const LoginErrorMessage = styled.div`
  background: rgba(204, 51, 51, 0.15);
  border: 1px solid rgba(204, 51, 51, 0.4);
  border-radius: 6px;
  padding: 15px;
  margin-bottom: 20px;
`;

export const LoginErrorText = styled.p`
  color: #f88;
  margin: 0;
  font-size: 14px;
`;

export const SignInButton = styled.button`
  background: #0079c1;
  color: white;
  border: none;
  padding: 15px 30px;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  width: 100%;
  transition: background-color 0.3s ease;
  margin-bottom: 20px;

  &:hover:not(:disabled) {
    background: #00619b;
  }

  &:disabled {
    background: #555;
    cursor: not-allowed;
  }
`;

export const PortalList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
  margin-bottom: 20px;
`;

export const PortalListLabel = styled.p`
  color: #fff;
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 6px;
`;

export const PortalButton = styled.button`
  background: transparent;
  color: #7ec4f0;
  border: 1px solid #0079c1;
  padding: 12px 20px;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  width: 100%;
  transition: background-color 0.2s ease, color 0.2s ease;

  &:hover:not(:disabled) {
    background: #0079c1;
    color: #fff;
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

export const LoginInfoSection = styled.div`
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #333;
`;

export const LoginInfoText = styled.p`
  color: #888;
  font-size: 14px;
  margin-bottom: 10px;
  line-height: 1.4;
`;

const spin = keyframes`
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
`;

export const LoadingSpinner = styled.div`
  width: 40px;
  height: 40px;
  margin: 0 auto 20px;
  border: 4px solid #333;
  border-top: 4px solid #0079c1;
  border-radius: 50%;
  animation: ${spin} 1s linear infinite;
`;
