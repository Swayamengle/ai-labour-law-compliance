import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Home, Users, BookOpen } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AdminUsersTab } from '../components/admin/AdminUsersTab';
import { AdminKBTab } from '../components/admin/AdminKBTab';

const AdminDashboard: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'users' | 'knowledge'>('users');

  if (user?.role !== 'admin') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#FEF2F2] text-[#991B1B]">
        <div className="text-center flex flex-col items-center">
          <ShieldAlert className="w-16 h-16 mb-4" />
          <h1 className="text-3xl font-bold mb-2">Access Denied</h1>
          <p>You do not have permission to view this page.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas font-sans text-primary transition-colors">
      <header className="bg-surface text-primary border-b border-border shadow-sm sticky top-0 z-10 transition-colors">
        <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <ShieldAlert className="w-6 h-6 text-[#EF4444]" />
            <h1 className="font-bold text-xl tracking-wide">Admin Dashboard</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-neutral text-sm hidden sm:inline-block">Logged in as {user.username || user.email}</span>
            <Link to="/app" className="bg-surface-inactive hover:bg-border text-primary px-3 py-1.5 rounded-sm text-sm font-bold transition-colors flex items-center gap-2 border border-border">
              <Home className="w-4 h-4" /> Back to App
            </Link>
          </div>
        </div>
      </header>

      <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-col md:flex-row gap-6">
        
        {/* Sidebar Tabs */}
        <div className="w-full md:w-56 flex-shrink-0">
          <div className="bg-surface rounded-sm shadow-sm border border-border overflow-hidden transition-colors">
            <button
              onClick={() => setActiveTab('users')}
              className={`w-full flex items-center gap-3 px-4 py-3 text-sm font-bold transition-colors ${
                activeTab === 'users'
                  ? 'bg-canvas text-primary border-l-4 border-primary'
                  : 'text-secondary hover:bg-surface-inactive border-l-4 border-transparent'
              }`}
            >
              <Users className="w-5 h-5" />
              Users
            </button>
            <button
              onClick={() => setActiveTab('knowledge')}
              className={`w-full flex items-center gap-3 px-4 py-3 text-sm font-bold transition-colors ${
                activeTab === 'knowledge'
                  ? 'bg-canvas text-primary border-l-4 border-primary'
                  : 'text-secondary hover:bg-surface-inactive border-l-4 border-transparent'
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
