import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Users, MessageSquare, FileText, Calendar, Home, Loader2, RefreshCw } from 'lucide-react';
import { authApi } from '../api/auth';
import { useAuth } from '../context/AuthContext';

interface UserData {
  id: number;
  full_name: string;
  username: string | null;
  email: string;
  created_at: string;
  chat_count: number;
  document_count: number;
}

const AdminDashboard: React.FC = () => {
  const { user } = useAuth();
  const [users, setUsers] = useState<UserData[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchUsers = async () => {
    setIsLoading(true);
    setError('');
    try {
      const data = await authApi.getUsers();
      setUsers(data);
    } catch (err: any) {
      setError('Failed to fetch user data. Ensure you have admin privileges.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  if (user?.email !== 'swayam.mengle@gmail.com') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-red-50 text-red-800">
        <div className="text-center flex flex-col items-center">
          <ShieldAlert className="w-16 h-16 mb-4" />
          <h1 className="text-3xl font-bold mb-2">Access Denied</h1>
          <p>You do not have permission to view this page.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-800">
      <header className="bg-slate-900 text-white shadow-md sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <ShieldAlert className="w-6 h-6 text-red-400" />
            <h1 className="font-bold text-xl tracking-wide">Developer Admin Dashboard</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-slate-400 text-sm hidden sm:inline-block">Logged in as {user.email}</span>
            <Link to="/app" className="bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-md text-sm transition-colors flex items-center gap-2">
              <Home className="w-4 h-4" /> Back to App
            </Link>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">User Accounts</h2>
            <p className="text-slate-500 text-sm mt-1">Read-only overview of registered accounts.</p>
          </div>
          <button 
            onClick={fetchUsers} 
            disabled={isLoading}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 shadow-sm rounded-md text-slate-700 hover:bg-slate-50 transition-colors disabled:opacity-50"
          >
            {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            Refresh
          </button>
        </div>

        {error ? (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-4 rounded-lg shadow-sm">
            {error}
          </div>
        ) : isLoading ? (
          <div className="flex flex-col items-center justify-center h-64 bg-white border border-slate-200 rounded-lg shadow-sm">
            <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
            <p className="text-slate-500">Loading account data...</p>
          </div>
        ) : (
          <div className="bg-white shadow-sm border border-slate-200 rounded-lg overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200">
                <thead className="bg-slate-50">
                  <tr>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Account</th>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Username</th>
                    <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Created</th>
                    <th scope="col" className="px-6 py-3 text-center text-xs font-semibold text-slate-500 uppercase tracking-wider">Usage Stats</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-slate-200">
                  {users.map((u) => (
                    <tr key={u.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center gap-3">
                          <div className="h-10 w-10 rounded-full bg-slate-100 flex items-center justify-center text-slate-600 font-bold border border-slate-200">
                            {u.full_name.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className="text-sm font-medium text-slate-900">{u.full_name}</div>
                            <div className="text-sm text-slate-500">{u.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm text-slate-900 font-mono bg-slate-100 px-2 py-1 rounded inline-block">
                          {u.username || <span className="text-slate-400 italic">none</span>}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                        <div className="flex items-center gap-1.5">
                          <Calendar className="w-4 h-4 text-slate-400" />
                          {new Date(u.created_at).toLocaleDateString()}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                        <div className="flex items-center justify-center gap-6">
                          <div className="flex items-center gap-1.5 tooltip-container" title="Total Chats">
                            <MessageSquare className="w-4 h-4 text-blue-500" />
                            <span className="font-medium text-slate-700">{u.chat_count}</span>
                          </div>
                          <div className="flex items-center gap-1.5 tooltip-container" title="Total Documents">
                            <FileText className="w-4 h-4 text-emerald-500" />
                            <span className="font-medium text-slate-700">{u.document_count}</span>
                          </div>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            
            <div className="bg-slate-50 px-6 py-3 border-t border-slate-200 text-xs text-slate-500 flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <Users className="w-4 h-4" /> Total Users: {users.length}
              </div>
              <span className="italic">Data isolated directly from the database</span>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

export default AdminDashboard;
