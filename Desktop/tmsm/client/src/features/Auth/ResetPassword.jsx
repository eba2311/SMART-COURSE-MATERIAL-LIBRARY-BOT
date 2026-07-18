import { useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import api from '../../lib/axios';
import toast from 'react-hot-toast';

export default function ResetPassword() {
  const [search] = useSearchParams();
  const token = search.get('token');
  const email = search.get('email');
  const [password, setPassword] = useState('');
  const navigate = useNavigate();

  const handle = async (e) => {
    e.preventDefault();
    if (!password) return toast.error('Password required');
    try {
      await api.post('/auth/reset', { email, token, password });
      toast.success('Password reset. Please login.');
      navigate('/login');
    } catch (err) {
      toast.error(err.response?.data?.message || 'Reset failed');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center">
      <form onSubmit={handle} className="p-6 bg-white rounded shadow w-full max-w-md">
        <h2 className="text-lg font-bold mb-4">Reset password</h2>
        <input className="input mb-2" placeholder="New password" type="password" value={password} onChange={(e)=>setPassword(e.target.value)} />
        <button className="btn-primary w-full">Set new password</button>
      </form>
    </div>
  );
}
