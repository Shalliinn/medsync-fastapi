import React, { useEffect, useState } from 'react';
import { Users, Calendar, Activity, Plus, Search, LogOut, Stethoscope } from 'lucide-react';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Stats { totalPatients: number; pendingAppointments: number; todayAppointments: number; }
interface Patient { id: string; mrn: string; full_name: string; phone?: string; email?: string; created_at: string; }
interface Appointment { id: string; patient_id: string; provider_name: string; appointment_type: string; scheduled_at: string; status: string; duration_minutes: number; }

const STATUS_COLORS: Record<string, string> = {
  scheduled:  'bg-blue-500/10 text-blue-400 border-blue-500/30',
  confirmed:  'bg-green-500/10 text-green-400 border-green-500/30',
  completed:  'bg-slate-500/10 text-slate-400 border-slate-500/20',
  cancelled:  'bg-red-500/10 text-red-400 border-red-500/30',
  no_show:    'bg-orange-500/10 text-orange-400 border-orange-500/30',
};

export default function App() {
  const [token, setToken]       = useState(localStorage.getItem('ms_token') || '');
  const [email, setEmail]       = useState('');
  const [password, setPassword] = useState('');
  const [authErr, setAuthErr]   = useState('');
  const [tab, setTab]           = useState<'dashboard' | 'patients' | 'appointments'>('dashboard');
  const [stats, setStats]       = useState<Stats | null>(null);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [appointments, setAppts] = useState<Appointment[]>([]);
  const [search, setSearch]     = useState('');

  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };

  useEffect(() => { if (token) loadAll(); }, [token, tab]);

  const loadAll = async () => {
    try {
      if (tab === 'dashboard') {
        const r = await fetch(`${API}/api/v1/stats`, { headers });
        if (r.ok) setStats(await r.json());
      } else if (tab === 'patients') {
        const q = search ? `?search=${encodeURIComponent(search)}` : '';
        const r = await fetch(`${API}/api/v1/patients${q}`, { headers });
        if (r.ok) setPatients(await r.json());
      } else if (tab === 'appointments') {
        const r = await fetch(`${API}/api/v1/appointments`, { headers });
        if (r.ok) setAppts(await r.json());
      }
    } catch {}
  };

  useEffect(() => { if (token && tab === 'patients') loadAll(); }, [search]);

  const doAuth = async (e: React.FormEvent) => {
    e.preventDefault(); setAuthErr('');
    const tryLogin = async () => {
      const r = await fetch(`${API}/api/v1/auth/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) });
      return r.ok ? r.json() : null;
    };
    const tryRegister = async () => {
      const r = await fetch(`${API}/api/v1/auth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password, full_name: email.split('@')[0], role: 'admin' }) });
      return r.ok ? r.json() : null;
    };
    const data = await tryLogin() || await tryRegister();
    if (data?.access_token) { localStorage.setItem('ms_token', data.access_token); setToken(data.access_token); }
    else setAuthErr('Authentication failed');
  };

  const logout = () => { localStorage.removeItem('ms_token'); setToken(''); };

  if (!token) return (
    <div className="min-h-screen bg-[#0a1628] flex items-center justify-center">
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-3 mb-8 justify-center">
          <Stethoscope size={28} className="text-sky-400" />
          <span className="text-3xl font-bold text-white">MedSync</span>
        </div>
        <div className="bg-[#0f1f3d] border border-white/10 rounded-2xl p-8">
          <p className="text-slate-400 text-sm text-center mb-6">FastAPI · Python · PostgreSQL</p>
          <form onSubmit={doAuth} className="space-y-4">
            <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" placeholder="Email" required
              className="w-full bg-[#0a1628] border border-white/10 rounded-xl px-4 py-3 text-white placeholder-slate-600 focus:outline-none focus:border-sky-500 transition-colors" />
            <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Password" required minLength={8}
              className="w-full bg-[#0a1628] border border-white/10 rounded-xl px-4 py-3 text-white placeholder-slate-600 focus:outline-none focus:border-sky-500 transition-colors" />
            {authErr && <p className="text-red-400 text-sm">{authErr}</p>}
            <button type="submit" className="w-full bg-sky-600 hover:bg-sky-500 text-white font-semibold py-3 rounded-xl transition-colors">Sign In / Register</button>
          </form>
          <p className="text-slate-600 text-xs text-center mt-4">New email auto-registers · Swagger at /docs</p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#0a1628] text-white">
      <header className="border-b border-white/5 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Stethoscope size={20} className="text-sky-400" />
          <span className="font-bold text-lg">MedSync</span>
          <span className="text-xs text-slate-600 ml-1">FastAPI · Python</span>
        </div>
        <div className="flex items-center gap-2">
          {(['dashboard','patients','appointments'] as const).map((t) => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-xl text-sm capitalize transition-colors ${tab === t ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-white'}`}>
              {t}
            </button>
          ))}
          <button onClick={logout} className="ml-4 text-slate-500 hover:text-white transition-colors"><LogOut size={16} /></button>
        </div>
      </header>

      <div className="max-w-5xl mx-auto p-8">

        {tab === 'dashboard' && stats && (
          <div className="space-y-6">
            <h1 className="text-2xl font-bold">Dashboard</h1>
            <div className="grid grid-cols-3 gap-4">
              {[
                { label: 'Total Patients',       val: stats.totalPatients,        icon: <Users size={20} />,    color: 'text-sky-400' },
                { label: 'Pending Appointments', val: stats.pendingAppointments,  icon: <Calendar size={20} />, color: 'text-violet-400' },
                { label: "Today's Appointments", val: stats.todayAppointments,    icon: <Activity size={20} />, color: 'text-emerald-400' },
              ].map(({ label, val, icon, color }) => (
                <div key={label} className="bg-[#0f1f3d] border border-white/10 rounded-2xl p-6">
                  <div className={`${color} mb-3`}>{icon}</div>
                  <p className={`text-4xl font-bold ${color}`}>{val}</p>
                  <p className="text-slate-400 text-sm mt-1">{label}</p>
                </div>
              ))}
            </div>
            <div className="bg-[#0f1f3d] border border-white/10 rounded-2xl p-6">
              <h2 className="text-slate-400 text-xs uppercase tracking-widest mb-4">API Docs</h2>
              <p className="text-slate-300 text-sm">Full interactive Swagger UI available at <a href={`${API}/docs`} target="_blank" rel="noreferrer" className="text-sky-400 underline">{API}/docs</a></p>
              <p className="text-slate-500 text-xs mt-2">All endpoints documented with request/response schemas, auth requirements, and example payloads.</p>
            </div>
          </div>
        )}

        {tab === 'patients' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h1 className="text-2xl font-bold">Patients</h1>
            </div>
            <div className="relative">
              <Search size={14} className="absolute left-4 top-3.5 text-slate-600" />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by name or MRN…"
                className="w-full bg-[#0f1f3d] border border-white/10 rounded-xl pl-10 pr-4 py-3 text-white placeholder-slate-600 focus:outline-none focus:border-sky-500 text-sm" />
            </div>
            <div className="space-y-2">
              {patients.length === 0 && (
                <div className="bg-[#0f1f3d] border border-white/5 rounded-2xl p-12 text-center text-slate-600">
                  <Users size={32} className="mx-auto mb-3 opacity-30" />
                  <p>No patients found — use POST /api/v1/patients to add one</p>
                </div>
              )}
              {patients.map((p) => (
                <div key={p.id} className="bg-[#0f1f3d] border border-white/10 hover:border-white/20 rounded-xl px-5 py-4 flex items-center justify-between transition-all">
                  <div>
                    <p className="font-semibold text-white">{p.full_name}</p>
                    <p className="text-slate-500 text-sm font-mono">{p.mrn}{p.phone ? ` · ${p.phone}` : ''}</p>
                  </div>
                  <p className="text-slate-600 text-xs">{new Date(p.created_at).toLocaleDateString()}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'appointments' && (
          <div className="space-y-4">
            <h1 className="text-2xl font-bold">Appointments</h1>
            <div className="space-y-2">
              {appointments.length === 0 && (
                <div className="bg-[#0f1f3d] border border-white/5 rounded-2xl p-12 text-center text-slate-600">
                  <Calendar size={32} className="mx-auto mb-3 opacity-30" />
                  <p>No appointments — use POST /api/v1/appointments to schedule one</p>
                </div>
              )}
              {appointments.map((a) => (
                <div key={a.id} className="bg-[#0f1f3d] border border-white/10 rounded-xl px-5 py-4 flex items-center justify-between">
                  <div>
                    <p className="font-semibold text-white capitalize">{a.appointment_type} · {a.provider_name}</p>
                    <p className="text-slate-500 text-sm">{new Date(a.scheduled_at).toLocaleString()} · {a.duration_minutes} min</p>
                  </div>
                  <span className={`text-xs px-3 py-1 rounded-full border capitalize font-medium ${STATUS_COLORS[a.status] || STATUS_COLORS.scheduled}`}>
                    {a.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
