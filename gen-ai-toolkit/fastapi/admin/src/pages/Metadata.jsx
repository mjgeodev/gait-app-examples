import Editor from '../components/Editor';
import './FormPages.css';

const Metadata = ({ endpoint, title }) => {
  return (
    <div className="form-page">
      <header className="fel-header">
        <div className="header-with-selector">
          <h1>{title + ' '}Configuration</h1>
        </div>
      </header>
      <Editor fetchEndpoint={endpoint} title={title} />
    </div>
  );
};

export default Metadata;
