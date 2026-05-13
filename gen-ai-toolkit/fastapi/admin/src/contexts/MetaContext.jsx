import { createContext, useState } from 'react';

const MetaContext = createContext();

export const MetaProvider = ({ children }) => {
  const [knowledgeBase, setKnowledgeBase] = useState('');

  const value = {
    knowledgeBase,
    setKnowledgeBase
  };

  return <MetaContext.Provider value={value}>{children}</MetaContext.Provider>;
};

export default MetaContext;
