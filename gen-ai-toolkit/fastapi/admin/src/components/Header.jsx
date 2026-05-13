import { useContext } from 'react';
import AuthContext from '../contexts/AuthContext';
import KnowledgeBaseSelector from './KnowledgeBaseSelector';
import UserMenu from './UserMenu';
import './Header.css';

const Header = () => {
  const { config } = useContext(AuthContext);

  const title = config?.header?.title || 'Gen AI Toolkit Admin Panel';
  const logo = config?.header?.logo;

  return (
    <header className="header glass-container">
      <div className="header-title-section">
        {logo && (
          <img
            src={logo.src}
            alt={logo.alt || 'Logo'}
            width={logo.width || 32}
            height={logo.height || 30}
            className="header-logo"
          />
        )}
        <h1>{title}</h1>
      </div>
      <div className="header-options">
        <KnowledgeBaseSelector />
        <UserMenu />
      </div>
    </header>
  );
};

export default Header;
