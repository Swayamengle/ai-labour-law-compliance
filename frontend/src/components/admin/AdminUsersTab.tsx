import React, { useEffect, useState, useMemo } from 'react';
import { Calendar, Loader2, RefreshCw, Edit2, Check, X, Search, ChevronUp, ChevronDown, ChevronLeft, ChevronRight, Trash2, Users } from 'lucide-react';
import { authApi } from '../../api/auth';
import { useAuth } from '../../context/AuthContext';
import { useSupport } from '../../context/SupportContext';

interface UserData {
  id: number;
  full_name: string;
  username: string | null;
  email: string;
  created_at: string;
  dob: string | null;
  role: string;
  chat_count: number;
  document_count: number;
}

type SortField = 'full_name' | 'username' | 'email' | 'created_at' | 'role';
type SortOrder = 'asc' | 'desc';

interface Props {
  onNavigateToSupport?: (userId: number) => void;
}

export const AdminUsersTab: React.FC<Props> = ({ onNavigateToSupport }) => {
  const { user, refreshUser } = useAuth();
  const { lastEvent } = useSupport();
  const [users, setUsers] = useState<UserData[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Search & Sort state
  const [searchQuery, setSearchQuery] = useState('');
  const [sortField, setSortField] = useState<SortField>('created_at');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const usersPerPage = 50;

  // Edit state
  const [editingUserId, setEditingUserId] = useState<number | null>(null);
  const [editUsername, setEditUsername] = useState('');
  const [editError, setEditError] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  // Delete state
  const [userToDelete, setUserToDelete] = useState<UserData | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const [supportData, setSupportData] = useState<Record<number, { unread_count: number; last_activity_at?: string | null }>>({});

  const fetchUsers = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [usersResponse, supportResponse] = await Promise.all([
        authApi.getUsers(),
        import('../../api/support').then(m => m.getAdminUsers())
      ]);
      setUsers(usersResponse);
      
      const supportMap: Record<number, { unread_count: number; last_activity_at?: string | null }> = {};
      supportResponse.forEach(s => {
        supportMap[s.user_id] = { unread_count: s.unread_count, last_activity_at: s.last_activity_at };
      });
      setSupportData(supportMap);
    } catch (err: any) {
      setError('Failed to fetch user data. Ensure you have admin privileges.');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchSupportOnly = async () => {
    try {
      const supportResponse = await import('../../api/support').then(m => m.getAdminUsers());
      const supportMap: Record<number, { unread_count: number; last_activity_at?: string | null }> = {};
      supportResponse.forEach(s => {
        supportMap[s.user_id] = { unread_count: s.unread_count, last_activity_at: s.last_activity_at };
      });
      setSupportData(supportMap);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  useEffect(() => {
    if (lastEvent) {
      if (lastEvent.type === 'support_conversation_created' || lastEvent.type === 'support_message_created' || lastEvent.type === 'support_conversation_closed' || lastEvent.type === 'support_conversation_deleted' || lastEvent.type === 'support_messages_read') {
        fetchSupportOnly();
      }
    }
  }, [lastEvent]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder('asc');
    }
    setCurrentPage(1); // Reset to first page on sort change
  };

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearchQuery(e.target.value);
    setCurrentPage(1); // Reset to first page on search change
  };

  const handleEditClick = (user: UserData) => {
    setEditingUserId(user.id);
    setEditUsername(user.username || '');
    setEditError('');
  };

  const handleCancelEdit = () => {
    setEditingUserId(null);
    setEditUsername('');
    setEditError('');
  };

  const handleSaveUsername = async (userId: number) => {
    setEditError('');
    const trimmed = editUsername.trim();
    if (!trimmed) {
      setEditError('Username cannot be empty.');
      return;
    }
    const usernameRegex = /^[A-Za-z0-9_]{3,20}$/;
    if (!usernameRegex.test(trimmed)) {
      setEditError('3-20 characters, letters/numbers/_ only.');
      return;
    }

    setIsSaving(true);
    try {
      await authApi.updateUsername(userId, trimmed);
      setUsers(users.map(u => u.id === userId ? { ...u, username: trimmed } : u));
      setEditingUserId(null);
      // Sync global auth state if the admin edited their own username
      if (user?.id === userId) {
        await refreshUser();
      }
    } catch (err: any) {
      if (err.response?.status === 409) {
        setEditError('Username already taken.');
      } else {
        setEditError('Failed to update username.');
      }
    } finally {
      setIsSaving(false);
    }
  };

  const confirmDeleteUser = async () => {
    if (!userToDelete) return;
    setIsDeleting(true);
    setDeleteError('');
    try {
      await authApi.deleteUser(userToDelete.id);
      setUsers(users.filter(u => u.id !== userToDelete.id));
      setUserToDelete(null);
    } catch (err: any) {
      setDeleteError(err.response?.data?.detail || 'Failed to delete user account.');
    } finally {
      setIsDeleting(false);
    }
  };

  // Filter and Sort logic
  const filteredUsers = useMemo(() => {
    return users.filter(u => {
      const query = searchQuery.toLowerCase();
      return (
        (u.username?.toLowerCase().includes(query)) ||
        (u.full_name.toLowerCase().includes(query)) ||
        (u.email.toLowerCase().includes(query))
      );
    });
  }, [users, searchQuery]);

  const sortedUsers = useMemo(() => {
    return [...filteredUsers].sort((a, b) => {
      let aVal = a[sortField] || '';
      let bVal = b[sortField] || '';
      
      if (typeof aVal === 'string') aVal = aVal.toLowerCase();
      if (typeof bVal === 'string') bVal = bVal.toLowerCase();

      if (aVal < bVal) return sortOrder === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortOrder === 'asc' ? 1 : -1;
      return 0;
    });
  }, [filteredUsers, sortField, sortOrder]);

  // Pagination logic
  const totalPages = Math.ceil(sortedUsers.length / usersPerPage) || 1;
  const paginatedUsers = sortedUsers.slice((currentPage - 1) * usersPerPage, currentPage * usersPerPage);

  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return <div className="w-4 h-4 text-neutral group-hover:text-secondary"><ChevronUp className="w-4 h-4 opacity-50" /></div>;
    return sortOrder === 'asc' ? <ChevronUp className="w-4 h-4 text-accent" /> : <ChevronDown className="w-4 h-4 text-accent" />;
  };

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)] animate-fade-up">
      <div className="flex items-center justify-between mb-4 flex-shrink-0 gap-4">
        <div>
          <h2 className="text-xl font-bold text-primary tracking-tight">User Accounts</h2>
          <p className="text-secondary text-xs mt-0.5 font-medium">Manage registered users and roles.</p>
        </div>
        <button 
          onClick={fetchUsers} 
          disabled={isLoading}
          className="btn-secondary px-3 py-1.5 text-sm disabled:opacity-50 shrink-0"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Refresh
        </button>
      </div>

      {error ? (
        <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 px-4 py-4 rounded-xl shadow-soft mb-6 flex-shrink-0 text-sm font-medium">
          {error}
        </div>
      ) : isLoading ? (
        <div className="card flex flex-col items-center justify-center flex-1">
          <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
          <p className="text-secondary font-medium text-sm">Loading account data...</p>
        </div>
      ) : (
        <div className="card flex flex-col flex-1 overflow-hidden min-h-0 transition-colors">
          
          <div className="p-3 border-b border-border bg-canvas flex-shrink-0 transition-colors">
            <div className="relative max-w-md">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-neutral w-4 h-4 pointer-events-none" />
              <input
                type="search"
                autoComplete="off"
                placeholder="Search by username, name, or email..."
                value={searchQuery}
                onChange={handleSearchChange}
                className="input pl-9 pr-3 py-2 text-sm shadow-sm"
              />
            </div>
          </div>

          {/* Table Container with scrollbars */}
          <div className="flex-1 overflow-auto border-b border-border">
            <table className="min-w-full divide-y divide-border border-collapse">
              <thead className="bg-canvas sticky top-0 z-10 shadow-sm transition-colors">
                <tr>
                  <th scope="col" className="group px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider cursor-pointer hover:bg-surface-inactive border-x border-border transition-colors" onClick={() => handleSort('full_name')}>
                    <div className="flex items-center justify-between gap-1">Account <SortIcon field="full_name" /></div>
                  </th>
                  <th scope="col" className="group px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider cursor-pointer hover:bg-surface-inactive border-r border-border transition-colors" onClick={() => handleSort('username')}>
                    <div className="flex items-center justify-between gap-1">Username <SortIcon field="username" /></div>
                  </th>
                  <th scope="col" className="group px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider cursor-pointer hover:bg-surface-inactive border-r border-border transition-colors" onClick={() => handleSort('role')}>
                    <div className="flex items-center justify-between gap-1">Role <SortIcon field="role" /></div>
                  </th>
                  <th scope="col" className="px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider border-r border-border">
                    DOB
                  </th>
                  <th scope="col" className="group px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider cursor-pointer hover:bg-surface-inactive border-r border-border transition-colors" onClick={() => handleSort('created_at')}>
                    <div className="flex items-center justify-between gap-1">Created <SortIcon field="created_at" /></div>
                  </th>
                  <th scope="col" className="px-4 py-2.5 text-left text-[11px] font-bold text-secondary uppercase tracking-wider border-r border-border">
                    Support
                  </th>
                  <th scope="col" className="px-4 py-2.5 text-right text-[11px] font-bold text-secondary uppercase tracking-wider border-r border-border">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-surface divide-y divide-border transition-colors">
                {paginatedUsers.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-12 text-center">
                      <div className="w-11 h-11 rounded-full bg-surface-inactive flex items-center justify-center mx-auto mb-3">
                        <Users className="w-5 h-5 text-neutral" />
                      </div>
                      <p className="text-secondary font-medium text-sm">No users found.</p>
                    </td>
                  </tr>
                ) : (
                  paginatedUsers.map((u) => (
                    <tr key={u.id} className="hover:bg-canvas transition-colors">
                      <td className="px-4 py-2.5 whitespace-nowrap border-x border-border">
                        <div className="flex items-center gap-2.5">
                          <div className="h-8 w-8 rounded-xl bg-accent-light flex items-center justify-center text-accent font-bold text-xs shrink-0">
                            {u.full_name.charAt(0).toUpperCase()}
                          </div>
                          <div className="min-w-0">
                            <div className="text-sm font-bold text-primary leading-tight truncate">{u.full_name}</div>
                            <div className="text-xs text-secondary font-medium truncate">{u.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap border-r border-border">
                        {editingUserId === u.id ? (
                          <div className="flex flex-col gap-1">
                            <div className="flex items-center gap-1.5">
                              <input
                                type="text"
                                autoComplete="off"
                                value={editUsername}
                                onChange={(e) => setEditUsername(e.target.value)}
                                className="input px-2 py-1 text-xs"
                                placeholder="New username"
                                autoFocus
                              />
                              <button onClick={() => handleSaveUsername(u.id)} disabled={isSaving} className="text-emerald-600 hover:text-emerald-700 p-1.5 bg-emerald-50 dark:bg-emerald-950/40 rounded-lg transition-colors">
                                {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                              </button>
                              <button onClick={handleCancelEdit} disabled={isSaving} className="text-red-600 hover:text-red-700 p-1.5 bg-red-50 dark:bg-red-950/40 rounded-lg transition-colors">
                                <X className="w-4 h-4" />
                              </button>
                            </div>
                            {editError && <span className="text-xs text-red-600 dark:text-red-400 font-bold">{editError}</span>}
                          </div>
                        ) : (
                          <div className="flex items-center gap-1.5 group">
                            <div className="text-sm text-primary font-mono bg-canvas px-2 py-0.5 rounded-lg border border-border inline-block font-medium">
                              {u.username || <span className="text-neutral italic">none</span>}
                            </div>
                            <button onClick={() => handleEditClick(u)} className="opacity-0 group-hover:opacity-100 text-neutral hover:text-accent transition-all p-1.5 bg-surface-inactive rounded-lg border border-transparent hover:border-border">
                              <Edit2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap border-r border-border">
                        <span className={`px-2.5 py-1 rounded-full text-[11px] uppercase tracking-wider font-bold border ${u.role === 'admin' ? 'bg-indigo-50 border-indigo-200 text-indigo-700 dark:bg-indigo-950/50 dark:border-indigo-800 dark:text-indigo-300' : 'bg-surface-inactive border-border text-secondary'}`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap text-xs text-secondary font-medium border-r border-border">
                        {u.dob ? new Date(u.dob).toLocaleDateString() : <span className="italic opacity-60">Not provided</span>}
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap text-xs text-secondary font-medium border-r border-border">
                        <div className="flex items-center gap-1.5">
                          <Calendar className="w-3.5 h-3.5 text-neutral" />
                          {new Date(u.created_at).toLocaleDateString()}
                        </div>
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap border-r border-border">
                        {supportData[u.id]?.unread_count > 0 && (
                          <button
                            onClick={() => onNavigateToSupport && onNavigateToSupport(u.id)}
                            className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-50 hover:bg-red-100 text-red-700 dark:bg-red-950/40 dark:hover:bg-red-950/60 dark:text-red-300 transition-colors font-bold text-xs"
                            title="View Unread Support Messages"
                          >
                            <span className="relative flex h-2 w-2">
                              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                              <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500"></span>
                            </span>
                            {supportData[u.id].unread_count}
                          </button>
                        )}
                      </td>
                      <td className="px-4 py-2.5 whitespace-nowrap text-right text-sm font-bold border-border">
                        {user?.id !== u.id && (
                          <button
                            onClick={() => setUserToDelete(u)}
                            className="text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300 bg-red-50 hover:bg-red-100 dark:bg-red-950/40 dark:hover:bg-red-950/60 p-1.5 rounded-lg transition-colors"
                            title="Delete Account"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          
          {/* Pagination Controls */}
          <div className="bg-canvas px-6 py-3 flex items-center justify-between flex-shrink-0 transition-colors">
            <div className="text-sm text-secondary font-medium">
              Showing <span className="font-bold text-primary">{Math.min((currentPage - 1) * usersPerPage + 1, sortedUsers.length)}</span> to <span className="font-bold text-primary">{Math.min(currentPage * usersPerPage, sortedUsers.length)}</span> of <span className="font-bold text-primary">{sortedUsers.length}</span> matching users
              {searchQuery && ` (filtered from ${users.length} total)`}
            </div>
            
            <div className="flex items-center gap-2">
              <button
                onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
                disabled={currentPage === 1}
                className="p-1.5 rounded-lg bg-surface border border-border text-primary hover:bg-surface-inactive disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                title="Previous Page"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              <span className="text-sm text-primary font-bold px-2">
                Page {currentPage} of {totalPages}
              </span>
              <button
                onClick={() => setCurrentPage(prev => Math.min(prev + 1, totalPages))}
                disabled={currentPage === totalPages || totalPages === 0}
                className="p-1.5 rounded-lg bg-surface border border-border text-primary hover:bg-surface-inactive disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                title="Next Page"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {userToDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-md">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md border border-border overflow-hidden animate-fade-up">
            <div className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 rounded-xl bg-red-50 dark:bg-red-950/40">
                  <Trash2 className="w-6 h-6 text-red-600 dark:text-red-400" />
                </div>
                <h3 className="text-lg font-bold text-primary tracking-tight">Delete Account?</h3>
              </div>
              
              <div className="text-sm text-secondary font-medium mb-6 space-y-3">
                <p>
                  Are you sure you want to permanently delete the account for <strong className="text-primary">{userToDelete.full_name}</strong>?
                </p>
                <div className="p-3.5 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-xl text-red-800 dark:text-red-300">
                  <p className="font-bold mb-1">This will permanently delete:</p>
                  <ul className="list-disc pl-5 space-y-1 font-medium">
                    <li>The user account itself</li>
                    <li>ALL chat history and messages</li>
                    <li>ALL uploaded documents and files</li>
                  </ul>
                  <p className="mt-2 font-bold">This action cannot be undone.</p>
                </div>
                {deleteError && (
                  <p className="text-red-600 dark:text-red-400 font-bold text-center mt-2">{deleteError}</p>
                )}
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  onClick={() => {
                    setUserToDelete(null);
                    setDeleteError('');
                  }}
                  disabled={isDeleting}
                  className="btn-secondary px-4 py-2 text-sm disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmDeleteUser}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-bold text-white bg-red-600 hover:bg-red-700 rounded-xl shadow-sm transition-colors flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isDeleting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                  {isDeleting ? 'Deleting...' : 'Delete Account'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
