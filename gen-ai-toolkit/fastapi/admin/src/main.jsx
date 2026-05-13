import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { AuthProvider } from './contexts/AuthContext';
import './index.css';
import { MetaProvider } from './contexts/MetaContext';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <AuthProvider>
      <MetaProvider>
        <App />
      </MetaProvider>
    </AuthProvider>
  </React.StrictMode>
);
