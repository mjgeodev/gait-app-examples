import { NavLink } from 'react-router-dom';
import { useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  Cpu,
  FileBracesCorner,
  Sparkles,
  FileText,
  Home,
  Layers,
  Layers2,
  Layers3,
  MessageCircleMore,
  Route,
  SquarePen,
} from 'lucide-react';

const Sidebar = () => {
  const [expandedItems, setExpandedItems] = useState({});

  const toggleExpanded = (key) => {
    setExpandedItems((prev) => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  const menuItems = [
    {
      path: '/home',
      icon: Home,
      label: 'Home',
      exact: true
    },
    {
      key: 'fel0',
      icon: Layers,
      label: 'FEL 0',
      expandable: true,
      children: [
        {
          path: '/fel0/form',
          icon: FileText,
          label: 'Form'
        },
        {
          path: '/fel0/editor',
          icon: SquarePen,
          label: 'Editor'
        }
      ]
    },
    {
      key: 'fel1',
      icon: Layers2,
      label: 'FEL 1',
      expandable: true,
      children: [
        {
          path: '/fel1/form',
          icon: FileText,
          label: 'Form'
        },
        {
          path: '/fel1/editor',
          icon: SquarePen,
          label: 'Editor'
        }
      ]
    },
    {
      key: 'fel2',
      icon: Layers3,
      label: 'FEL 2',
      expandable: true,
      children: [
        {
          path: '/fel2/form',
          icon: FileText,
          label: 'Form'
        },
        {
          path: '/fel2/editor',
          icon: SquarePen,
          label: 'Editor'
        }
      ]
    },
    {
      path: '/felsimulator',
      icon: Layers3,
      label: 'FEL Simulator'
    },
    {
      path: '/feedback',
      icon: MessageCircleMore,
      label: 'Feedback'
    }
  ];

  const advancedMenuItems = [
    {
      path: '/metadata',
      icon: FileBracesCorner,
      label: 'Metadata'
    },
    {
      path: '/skills',
      icon: Sparkles,
      label: 'Skills'
    },
    {
      path: '/addLayer',
      icon: Layers,
      label: 'Add Layer'
    },
    // {
    //   path: '/examples',
    //   icon: BookCheck,
    //   label: 'Examples'
    // },
    {
      path: '/embeddings',
      icon: Cpu,
      label: 'Embeddings'
    },
    {
      path: '/routes',
      icon: Route,
      label: 'Routes'
    }
  ];

  const renderSidebarItem = (item) => {
    const IconComponent = item.icon;

    // Handle expandable items with children
    if (item.expandable && item.children) {
      const isExpanded = expandedItems[item.key];
      const ChevronIcon = isExpanded ? ChevronDown : ChevronRight;

      return (
        <li key={item.key}>
          <div
            className="expandable-item"
            onClick={() => toggleExpanded(item.key)}
          >
            <span className="directory-icon">
              <IconComponent size={16} stroke="#7ee8fa" strokeWidth={2} />
            </span>
            {item.label}
            <span className="chevron-icon">
              <ChevronIcon size={16} stroke="#7ee8fa" strokeWidth={2} />
            </span>
          </div>
          {isExpanded && (
            <ul className="child-items">
              {item.children.map((child) => {
                const ChildIconComponent = child.icon;
                return (
                  <li key={child.path}>
                    <NavLink
                      to={child.path}
                      className={({ isActive }) => (isActive ? 'active' : '')}
                      end={child.exact}
                    >
                      <span className="directory-icon">
                        <ChildIconComponent
                          size={14}
                          stroke="#7ee8fa"
                          strokeWidth={2}
                        />
                      </span>
                      {child.label}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          )}
        </li>
      );
    }

    // Handle regular clickable items
    return (
      <li key={item.path}>
        <NavLink
          to={item.path}
          className={({ isActive }) => (isActive ? 'active' : '')}
          end={item.exact}
        >
          <span className="directory-icon">
            <IconComponent size={16} stroke="#7ee8fa" strokeWidth={2} />
          </span>
          {item.label}
        </NavLink>
      </li>
    );
  };

  return (
    <div className="sidebars-container">
      <nav className="sidebar glass-container">
        <ul>{menuItems.map(renderSidebarItem)}</ul>
      </nav>
      <nav className="sidebar advanced-sidebar glass-container">
        <ul>{advancedMenuItems.map(renderSidebarItem)}</ul>
      </nav>
    </div>
  );
};

export default Sidebar;
