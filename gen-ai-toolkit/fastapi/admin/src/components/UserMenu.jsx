import { useRef, useState } from 'react';
import { useAuth } from '../hooks/useAuth';
import { LogOut, User, ChevronDown } from 'lucide-react';
import './UserMenu.css';
import useOutsideCallback from '../hooks/useOutsideCallback';
import { portalLabel } from '../utils';

const UserMenu = () => {
  const { user, signOut } = useAuth();
  const dropdownRef = useRef(null);

  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const handleSignOut = async () => {
    await signOut();
    setIsDropdownOpen(false);
  };

  const toggleDropdown = () => {
    setIsDropdownOpen(!isDropdownOpen);
  };

  useOutsideCallback(dropdownRef, (e) => {
    if (isDropdownOpen && !e.target.closest('#user-menu-btn')) {
      toggleDropdown();
    }
  });

  if (!user) return null;

  return (
    <div className="user-menu">
      <button
        className="user-menu-trigger"
        id="user-menu-btn"
        onClick={toggleDropdown}
        aria-label="User menu"
        aria-expanded={isDropdownOpen}
      >
        {user.thumbnail ? (
          <img
            src={user.thumbnail}
            alt={user.fullName || user.username}
            className="user-avatar"
          />
        ) : (
          <div className="user-avatar-placeholder">
            <User size={18} />
          </div>
        )}
        <ChevronDown
          size={16}
          className={`chevron ${isDropdownOpen ? 'rotated' : ''}`}
        />
      </button>

      {isDropdownOpen && (
        <div className="user-menu-dropdown" ref={dropdownRef}>
          <div className="user-info">
            <div className="user-details">
              <strong>{user.fullName || user.username}</strong>
              {user.email && <div className="user-email">{user.email}</div>}
              {user.portal?.url && (
                <div className="user-portal">{portalLabel(user.portal.url)}</div>
              )}
            </div>
          </div>
          <hr />
          <button
            className="dropdown-item sign-out-item"
            onClick={handleSignOut}
          >
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      )}
    </div>
  );
};

export default UserMenu;
