import React, { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from '../AuthContext';
import { apiClient } from '../api';

export default function Login({ register = false }: { register?: boolean }) {
  const auth = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  if (!auth.loading && auth.user) return <Navigate to="/" replace />;
  const act = async (demo: boolean) => {
    setBusy(true); setError('');
    try {
      if (demo) await auth.tryDemo();
      else {
        if (register) await apiClient.register(username, password);
        await auth.login(username, password);
      }
      navigate('/', { replace: true });
    } catch (err) {
      const detail = axios.isAxiosError(err) ? err.response?.data?.detail : null;
      setError(typeof detail === 'string' ? detail : 'Could not sign in. Check your username/password and retry.');
    } finally { setBusy(false); }
  };
  return <main className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
    <div className="bg-white border rounded-xl p-8 max-w-md w-full space-y-4">
      <h1 className="text-2xl font-bold">CAD2BOQ — {register ? 'Create account' : 'Sign in'}</h1>
      <form onSubmit={e => { e.preventDefault(); void act(false); }} className="space-y-4">
        <label className="block">Username
          <input className="block border rounded p-2 w-full" autoComplete="username" required minLength={3} maxLength={64}
            pattern="[a-zA-Z0-9_-]+" value={username} onChange={e => setUsername(e.target.value)} />
        </label>
        <label className="block">Password (at least 10 characters)
          <input className="block border rounded p-2 w-full" type="password" autoComplete={register ? 'new-password' : 'current-password'}
            required minLength={10} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} />
        </label>
        <button disabled={busy || auth.loading} className="bg-blue-700 text-white rounded px-4 py-2 disabled:opacity-50">{busy ? 'Working…' : register ? 'Register' : 'Sign in'}</button>
      </form>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <Link className="block text-blue-700 underline" to={register ? '/login' : '/register'}>{register ? 'Already registered? Sign in' : 'Create an account'}</Link>
      <button disabled={busy || auth.loading} onClick={() => void act(true)} className="border rounded px-4 py-2">Try demo</button>
      <p className="text-sm text-amber-800">Demo is shared and resettable. Other demo visitors can see or change its drawings. Use your own account for private work.</p>
    </div>
  </main>;
}
