import { useAuth } from '../AuthContext';
import React from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';

const Layout: React.FC = () => {
  const auth = useAuth();
  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar />
      <main className="flex-1 min-w-0 overflow-y-auto relative">
        {auth.user?.is_demo && <div className="bg-amber-100 text-amber-900 p-3" role="status">
          Shared demo: drawings and edits are visible to every demo visitor. Reset removes only the demo sample. Use a private account for personal work.
        </div>}
        <Outlet />
      </main>
    </div>
  );
};

export default Layout;
