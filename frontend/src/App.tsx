import React from 'react';
import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import NewDrawing from './pages/NewDrawing';
import DrawingDetail from './pages/DrawingDetail';
import Verification from './pages/Verification';
import BOQView from './pages/BOQView';
import Traceability from './pages/Traceability';

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="new" element={<NewDrawing />} />
        <Route path="drawing/:id" element={<DrawingDetail />} />
        <Route path="drawing/:id/verify" element={<Verification />} />
        <Route path="drawing/:id/boq" element={<BOQView />} />
        <Route path="drawing/:id/traceability" element={<Traceability />} />
      </Route>
    </Routes>
  );
}

export default App;
