import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate
} from 'react-router-dom';
import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import Home from './pages/Home';
import FEL0 from './pages/FEL0';
import FEL1 from './pages/FEL1';
import FEL2 from './pages/FEL2';
import Embeddings from './pages/Embeddings';
import Examples from './pages/Examples';
import AddLayer from './pages/AddLayer';
import Metadata from './pages/Metadata';
import './App.css';
import FelSimulator from './pages/FelSimulator';
import Feedback from './pages/Feedback';
import Skills from './pages/Skills';

function App() {
  return (
    <Router basename="admin">
      <ProtectedRoute>
        <Layout>
          <Routes>
            <Route path="/home" element={<Home />} />
            {/* FEL 0 Routes */}
            <Route path="/fel0/form" element={<FEL0 />} />
            <Route
              path="/fel0/editor"
              element={<Metadata endpoint="/fel0" title="FEL 0" />}
            />
            {/* FEL 1 Routes */}
            <Route path="/fel1/form" element={<FEL1 />} />
            <Route
              path="/fel1/editor"
              element={<Metadata endpoint="/fel1" title="FEL 1" />}
            />
            {/* FEL 2 Routes */}
            <Route path="/fel2/form" element={<FEL2 />} />
            <Route
              path="/fel2/editor"
              element={<Metadata endpoint="/fel2" title="FEL 2" />}
            />
            {/* Legacy redirects */}
            <Route
              path="/fel0"
              element={<Navigate to="/fel0/form" replace />}
            />
            <Route
              path="/fel1"
              element={<Navigate to="/fel1/form" replace />}
            />
            <Route
              path="/fel2"
              element={<Navigate to="/fel2/form" replace />}
            />
            <Route path="/embeddings" element={<Embeddings />} />
            {/* <Route path="/examples" element={<Examples />} /> */}
            <Route path="/addLayer" element={<AddLayer />} />
            <Route
              path="/routes"
              element={<Metadata endpoint="/routes" title="Routes" />}
            />
            <Route
              path="/metadata"
              element={<Metadata endpoint="/metadata" title="Metadata" />}
            />
            <Route
              path="/skills"
              element={<Skills />}
            />
            <Route path="/felsimulator" element={<FelSimulator />} />
            <Route path="/feedback" element={<Feedback />} />
            <Route path="*" element={<Navigate to="/home" replace />} />
          </Routes>
        </Layout>
      </ProtectedRoute>
    </Router>
  );
}

export default App;
