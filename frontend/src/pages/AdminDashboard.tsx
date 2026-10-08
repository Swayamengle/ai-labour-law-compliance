import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Home, Users, BookOpen, MessageSquare } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AdminUsersTab } from '../components/admin/AdminUsersTab';
import { AdminKBTab } from '../components/admin/AdminKBTab';
import { AdminSupportTab } from '../components/admin/AdminSupportTab';
import { getAdminUsers } from '../api/support';
import { useSupport } from '../context/SupportContext';

const AdminDashboard: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'users' | 'knowledge' | 'support'>('users');
  const [initialSupportUserId, setInitialSupportUserId] = useState<number | null>(null);
  const [totalUnread, setTotalUnread] = useState(0);
  const { lastEvent } = useSupport();

  const fetchUnreadCount = async () => {
    try {
      const users = await getAdminUsers();
      const total = users.reduce((acc, u) => acc + u.unread_count, 0);
      setTotalUnread(total);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    if (user?.role === 'admin') {
      fetchUnreadCount();
    }
  }, [user]);

  useEffect(() => {
    if (lastEvent) {
      if (lastEvent.type === 'support_conversation_created' || lastEvent.type === 'support_message_created' || lastEvent.type === 'support_conversation_closed' || lastEvent.type === 'support_messages_read' || lastEvent.type === 'support_conversation_deleted') {
        fetchUnreadCount();
      }
    }
  }, [lastEvent]);

  if (user?.role !== 'admin') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas p-4">
        <div className="card p-10 text-center max-w-md w-full flex flex-col items-center animate-fade-up">
          <div className="p-4 rounded-2xl bg-red-50 dark:bg-red-950/40 mb-5">
            <ShieldAlert className="w-10 h-10 text-red-600 dark:text-red-400" />
          </div>
          <h1 className="text-2xl font-bold text-primary mb-2 tracking-tight">Access Denied</h1>
          <p className="text-secondary font-medium text-sm">You do not have permission to view this page.</p>
        </div>
      </div>
    );
  }

  const tabs = [
    { id: 'users' as const, label: 'Users', icon: Users },
    { id: 'knowledge' as const, label: 'Knowledge Base', icon: BookOpen },
    { id: 'support' as const, label: 'Support', icon: MessageSquare },
  ];

  return (
    <div className="min-h-screen bg-canvas font-sans text-primary transition-colors">
      <header className="bg-surface text-primary border-b border-border shadow-soft sticky top-0 z-10 transition-colors">
        <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-1.5 rounded-xl bg-red-50 dark:bg-red-950/40">
              <ShieldAlert className="w-5 h-5 text-red-600 dark:text-red-400" />
            </div>
            <h1 className="font-bold text-lg tracking-tight">Admin Dashboard</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-neutral text-sm hidden sm:inline-block">Logged in as <span className="font-semibold text-secondary">{user.username || user.email}</span></span>
            <Link to="/app" className="btn-secondary px-3 py-1.5 text-sm">
              <Home className="w-4 h-4" /> Back to App
            </Link>
          </div>
        </div>
      </header>

      <div className="w-full max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-col md:flex-row gap-6">
        
        {/* Sidebar Tabs */}
        <div className="w-full md:w-60 flex-shrink-0">
          <nav className="card p-2 flex md:flex-col flex-row gap-1 overflow-x-auto transition-colors">
            {tabs.map(tab => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-3 px-4 py-3 text-sm font-bold rounded-xl transition-all whitespace-nowrap ${
                    isActive
                      ? 'bg-accent-light text-accent-ink shadow-soft'
                      : 'text-secondary hover:bg-surface-inactive hover:text-primary'
                  }`}
                >
                  <Icon className={`w-5 h-5 shrink-0 ${isActive ? 'text-accent' : ''}`} />
                  <span className="flex-1 text-left">{tab.label}</span>
                  {tab.id === 'support' && totalUnread > 0 && (
                    <span className="bg-red-600 text-white text-[10px] font-bold px-2 py-0.5 rounded-full shrink-0">
                      {totalUnread}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Main Content */}
        <main className="flex-1 min-w-0">
          {activeTab === 'users' ? (
            <AdminUsersTab onNavigateToSupport={(userId) => {
              setInitialSupportUserId(userId);
              setActiveTab('support');
            }} />
          ) : activeTab === 'knowledge' ? (
            <AdminKBTab />
          ) : (
            <AdminSupportTab initialUserId={initialSupportUserId} />
          )}
        </main>
      </div>
    </div>
  );
};

export default AdminDashboard;
