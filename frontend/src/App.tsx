import { AuthProvider, useAuth } from './AuthContext';
import Login from './pages/Login';
import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import NewDrawing from './pages/NewDrawing';
import DrawingDetail from './pages/DrawingDetail';
import Verification from './pages/Verification';
import BOQView from './pages/BOQView';
import Traceability from './pages/Traceability';

function ProtectedLayout() {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-8" role="status">Restoring session…</p>;
  return user ? <Layout /> : <Navigate to="/login" replace />;
}

function App() {
  return (
    <AuthProvider><Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Login register />} />
      <Route path="/" element={<ProtectedLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="new" element={<NewDrawing />} />
        <Route path="drawing/:id" element={<DrawingDetail />} />
        <Route path="drawing/:id/verify" element={<Verification />} />
        <Route path="drawing/:id/boq" element={<BOQView />} />
        <Route path="drawing/:id/traceability" element={<Traceability />} />
      </Route>
    </Routes></AuthProvider>
  );
}

export default App;
