import { useAuth } from '../AuthContext';
import React from 'react';
import { NavLink, useParams, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Upload, 
  FileText, 
  CheckCircle, 
  Table, 
  GitBranch, 
  Box
} from 'lucide-react';

const Sidebar: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const location = useLocation();
  const auth = useAuth();

  // Parse id from URL if useParams didn't catch it (due to nesting)
  const match = location.pathname.match(/\/drawing\/(\d+)/);
  const drawingId = id || (match ? match[1] : null);

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center px-4 py-3 text-sm font-medium transition-colors ${
      isActive
        ? 'bg-navy-800 text-blue-400 border-l-4 border-blue-500'
        : 'text-slate-300 hover:bg-navy-800 hover:text-white border-l-4 border-transparent'
    }`;

  return (
    <div className="w-64 bg-navy-900 h-full flex flex-col text-slate-300 border-r border-navy-800 shadow-xl">
      <div className="p-6">
        <div className="flex items-center gap-3">
          <div className="bg-blue-500 p-2 rounded-lg">
            <Box className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">CAD2BOQ</h1>
            <p className="text-xs text-slate-400 font-medium">Intelligent BOQ Generator</p>
          </div>
        </div>
      </div>

      <div className="px-4 py-2 text-sm">
        <p>Signed in: {auth.user?.username}</p>
        <button className="underline" onClick={auth.logout}>Log out</button>
      </div>
      <nav className="flex-1 py-4 flex flex-col gap-1 overflow-y-auto">
        <div className="px-4 pb-2 text-xs font-semibold text-slate-500 uppercase tracking-wider">
          Main Menu
        </div>
        <NavLink to="/" end className={navClass}>
          <LayoutDashboard className="w-5 h-5 mr-3" />
          Dashboard
        </NavLink>
        <NavLink to="/new" className={navClass}>
          <Upload className="w-5 h-5 mr-3" />
          New Drawing
        </NavLink>

        {drawingId && (
          <>
            <div className="px-4 pt-6 pb-2 text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Drawing #{drawingId}
            </div>
            <NavLink to={`/drawing/${drawingId}`} end className={navClass}>
              <FileText className="w-5 h-5 mr-3" />
              Overview
            </NavLink>
            <NavLink to={`/drawing/${drawingId}/verify`} className={navClass}>
              <CheckCircle className="w-5 h-5 mr-3" />
              Verification
            </NavLink>
            <NavLink to={`/drawing/${drawingId}/boq`} className={navClass}>
              <Table className="w-5 h-5 mr-3" />
              Bill of Quantities
            </NavLink>
            <NavLink to={`/drawing/${drawingId}/traceability`} className={navClass}>
              <GitBranch className="w-5 h-5 mr-3" />
              Traceability
            </NavLink>
          </>
        )}
      </nav>

      <div className="p-4 border-t border-navy-800 bg-navy-900/50">
        <div className="bg-navy-800 p-3 rounded border border-navy-700">
          <p className="text-xs text-center font-medium text-slate-300">Powered by Deterministic Analysis</p>
          <div className="mt-2 flex items-center justify-center">
            <span className="px-2 py-1 bg-green-500/20 text-green-400 text-[10px] uppercase font-bold rounded border border-green-500/30">
              No AI Hallucinations
            </span>
          </div>
        </div>
        <div className="mt-3 text-center text-[10px] text-slate-500">
          Version: MVP v1.0
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
