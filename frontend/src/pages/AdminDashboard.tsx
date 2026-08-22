import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Home, Users, BookOpen } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AdminUsersTab } from '../components/admin/AdminUsersTab';
import { AdminKBTab } from '../components/admin/AdminKBTab';

const AdminDashboard: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'users' | 'knowledge'>('users');

  if (user?.email !== 'swayam.mengle@gmail.com' && user?.role !== 'admin') {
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
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 font-sans text-slate-800 dark:text-slate-200 transition-colors">
      <header className="bg-slate-900 text-white shadow-md sticky top-0 z-10">
        <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <ShieldAlert className="w-6 h-6 text-red-400" />
            <h1 className="font-bold text-xl tracking-wide">Admin Dashboard</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-slate-400 text-sm hidden sm:inline-block">Logged in as {user.username || user.email}</span>
            <Link to="/app" className="bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-md text-sm transition-colors flex items-center gap-2">
              <Home className="w-4 h-4" /> Back to App
            </Link>
          </div>
        </div>
      </header>

      <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-col md:flex-row gap-4">
        
        {/* Sidebar Tabs */}
        <div className="w-full md:w-48 flex-shrink-0">
          <div className="bg-white dark:bg-slate-900 rounded-lg shadow-sm border border-slate-200 dark:border-slate-800 overflow-hidden">
            <button
              onClick={() => setActiveTab('users')}
              className={`w-full flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === 'users'
                  ? 'bg-accent/10 text-accent border-l-4 border-accent'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800 border-l-4 border-transparent'
              }`}
            >
              <Users className="w-5 h-5" />
              Users
            </button>
            <button
              onClick={() => setActiveTab('knowledge')}
              className={`w-full flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === 'knowledge'
                  ? 'bg-accent/10 text-accent border-l-4 border-accent'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800 border-l-4 border-transparent'
              }`}
            >
              <BookOpen className="w-5 h-5" />
              Knowledge Base
            </button>
          </div>
        </div>

        {/* Main Content */}
        <main className="flex-1 min-w-0">
          {activeTab === 'users' ? (
            <AdminUsersTab />
          ) : (
            <AdminKBTab />
          )}
        </main>
      </div>
    </div>
  );
};

export default AdminDashboard;
