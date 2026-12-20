import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../lib/axios';
import toast from 'react-hot-toast';

export default function Register() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name || !email || !password) return toast.error('Fill all fields');
    setLoading(true);
    try {
      const { data } = await api.post('/auth/register', { name, email, password });
      toast.success('Registered successfully. Check email or login.');
      navigate('/login');
    } catch (err) {
      toast.error(err.response?.data?.message || 'Registration failed');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center">
      <form onSubmit={handleSubmit} className="p-6 bg-white rounded shadow w-full max-w-md">
        <h2 className="text-lg font-bold mb-4">Register</h2>
        <input className="input mb-2" placeholder="Full name" value={name} onChange={(e)=>setName(e.target.value)} />
        <input className="input mb-2" placeholder="Email" value={email} onChange={(e)=>setEmail(e.target.value)} />
        <input className="input mb-2" placeholder="Password" type="password" value={password} onChange={(e)=>setPassword(e.target.value)} />
        <button className="btn-primary w-full">Create account</button>
      </form>
    </div>
  );
}
