import { useState } from 'react';
import api from '../../lib/axios';
import toast from 'react-hot-toast';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);

  const handle = async (e) => {
    e.preventDefault();
    if (!email) return toast.error('Email required');
    setLoading(true);
    try {
      await api.post('/auth/forgot', { email });
      toast.success('If the email exists, a reset link has been sent');
    } catch (err) {
      toast.error('Request failed');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center">
      <form onSubmit={handle} className="p-6 bg-white rounded shadow w-full max-w-md">
        <h2 className="text-lg font-bold mb-4">Forgot password</h2>
        <input className="input mb-2" placeholder="Email" value={email} onChange={(e)=>setEmail(e.target.value)} />
        <button className="btn-primary w-full">Send reset link</button>
      </form>
    </div>
  );
}
