import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import SearchPage from './pages/SearchPage';
import ReviewPage from './pages/ReviewPage';
import PPTPage from './pages/PPTPage';

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/review" element={<ReviewPage />} />
        <Route path="/ppt" element={<PPTPage />} />
      </Routes>
    </Layout>
  );
}
