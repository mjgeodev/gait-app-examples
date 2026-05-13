import { JsonEditor, githubDarkTheme } from 'json-edit-react';
import '../pages/FormPages.css';

/**
 * Metadata Editor Component
 *
 * A React component that provides a visual JSON editor interface for JSON viewing (No editing)
 *
 * Props:
 * @param {JSON} data - Data to display in the editor
 */
const Viewer = ({ data }) => {
  return (
    <div className="form-page">
      {data ? (
        <div className="metadata-viewer">
          <JsonEditor
            data={data}
            enableClipboard={false}
            restrictDrag
            theme={githubDarkTheme}
            restrictEdit={true}
            restrictAdd={true}
            restrictDelete={true}
            indent={3}
            rootName={'Response'}
            collapseClickZones={['header']}
            restrictTypeSelection
            maxWidth={'100%'}
          />
        </div>
      ) : (
        <></>
      )}
    </div>
  );
};

export default Viewer;
