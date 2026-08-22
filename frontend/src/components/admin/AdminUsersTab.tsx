import React, { useEffect, useState, useMemo } from 'react';
import { Calendar, Loader2, RefreshCw, Edit2, Check, X, Search, ChevronUp, ChevronDown, ChevronLeft, ChevronRight, Trash2 } from 'lucide-react';
import { authApi } from '../../api/auth';
import { useAuth } from '../../context/AuthContext';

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

export const AdminUsersTab: React.FC = () => {
  const { user, refreshUser } = useAuth();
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
    if (sortField !== field) return <div className="w-4 h-4 text-slate-300 dark:text-slate-600 group-hover:text-slate-400"><ChevronUp className="w-4 h-4 opacity-50" /></div>;
    return sortOrder === 'asc' ? <ChevronUp className="w-4 h-4 text-accent" /> : <ChevronDown className="w-4 h-4 text-accent" />;
  };

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)]">
      <div className="flex items-center justify-between mb-2 flex-shrink-0">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">User Accounts</h2>
          <p className="text-slate-500 dark:text-slate-400 text-xs mt-0.5">Manage registered users and roles.</p>
        </div>
        <button 
          onClick={fetchUsers} 
          disabled={isLoading}
          className="flex items-center gap-2 px-3 py-1.5 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm rounded-md text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors disabled:opacity-50 text-sm"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Refresh
        </button>
      </div>

      {error ? (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-4 rounded-lg shadow-sm mb-6 flex-shrink-0">
          {error}
        </div>
      ) : isLoading ? (
        <div className="flex flex-col items-center justify-center flex-1 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg shadow-sm">
          <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
          <p className="text-slate-500 dark:text-slate-400">Loading account data...</p>
        </div>
      ) : (
        <div className="flex flex-col flex-1 bg-white dark:bg-slate-800 shadow-sm border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden min-h-0">
          
          <div className="p-3 border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 flex-shrink-0">
            <div className="relative max-w-md">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-slate-400 w-4 h-4" />
              <input
                type="search"
                autoComplete="off"
                placeholder="Search by username, name, or email..."
                value={searchQuery}
                onChange={handleSearchChange}
                className="w-full pl-9 pr-3 py-1.5 border border-slate-300 dark:border-slate-600 rounded-md bg-white dark:bg-slate-950 text-slate-900 dark:text-white focus:outline-none focus:ring-1 focus:ring-accent transition-colors shadow-sm text-sm"
              />
            </div>
          </div>

          {/* Table Container with scrollbars */}
          <div className="flex-1 overflow-auto border-b border-slate-200 dark:border-slate-700">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-700 border-collapse">
              <thead className="bg-slate-100 dark:bg-slate-900 sticky top-0 z-10 shadow-sm">
                <tr>
                  <th scope="col" className="group px-4 py-2 text-left text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-800 border-x border-slate-200 dark:border-slate-700 transition-colors" onClick={() => handleSort('full_name')}>
                    <div className="flex items-center justify-between gap-1">Account <SortIcon field="full_name" /></div>
                  </th>
                  <th scope="col" className="group px-4 py-2 text-left text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-800 border-r border-slate-200 dark:border-slate-700 transition-colors" onClick={() => handleSort('username')}>
                    <div className="flex items-center justify-between gap-1">Username <SortIcon field="username" /></div>
                  </th>
                  <th scope="col" className="group px-4 py-2 text-left text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-800 border-r border-slate-200 dark:border-slate-700 transition-colors" onClick={() => handleSort('role')}>
                    <div className="flex items-center justify-between gap-1">Role <SortIcon field="role" /></div>
                  </th>
                  <th scope="col" className="px-4 py-2 text-left text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider border-r border-slate-200 dark:border-slate-700">
                    DOB
                  </th>
                  <th scope="col" className="group px-4 py-2 text-left text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-800 border-r border-slate-200 dark:border-slate-700 transition-colors" onClick={() => handleSort('created_at')}>
                    <div className="flex items-center justify-between gap-1">Created <SortIcon field="created_at" /></div>
                  </th>
                  <th scope="col" className="px-4 py-2 text-right text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider border-r border-slate-200 dark:border-slate-700">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-slate-800 divide-y divide-slate-200 dark:divide-slate-700">
                {paginatedUsers.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-12 text-center text-slate-500 dark:text-slate-400">
                      No users found.
                    </td>
                  </tr>
                ) : (
                  paginatedUsers.map((u) => (
                    <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors">
                      <td className="px-4 py-2 whitespace-nowrap border-x border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-2">
                          <div className="h-8 w-8 rounded-full bg-slate-100 dark:bg-slate-900 flex items-center justify-center text-slate-600 dark:text-slate-300 font-bold border border-slate-200 dark:border-slate-600 text-xs">
                            {u.full_name.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className="text-sm font-medium text-slate-900 dark:text-white leading-tight">{u.full_name}</div>
                            <div className="text-xs text-slate-500 dark:text-slate-400">{u.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap border-r border-slate-200 dark:border-slate-700">
                        {editingUserId === u.id ? (
                          <div className="flex flex-col gap-1">
                            <div className="flex items-center gap-1.5">
                              <input
                                type="text"
                                autoComplete="off"
                                value={editUsername}
                                onChange={(e) => setEditUsername(e.target.value)}
                                className="px-2 py-1 border border-slate-300 dark:border-slate-600 rounded text-xs bg-white dark:bg-slate-900 text-slate-900 dark:text-white focus:outline-none focus:ring-1 focus:ring-accent"
                                placeholder="New username"
                                autoFocus
                              />
                              <button onClick={() => handleSaveUsername(u.id)} disabled={isSaving} className="text-green-600 hover:text-green-700 p-1 bg-green-50 dark:bg-green-900/30 rounded">
                                {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                              </button>
                              <button onClick={handleCancelEdit} disabled={isSaving} className="text-red-500 hover:text-red-600 p-1 bg-red-50 dark:bg-red-900/30 rounded">
                                <X className="w-4 h-4" />
                              </button>
                            </div>
                            {editError && <span className="text-xs text-red-500 font-medium">{editError}</span>}
                          </div>
                        ) : (
                          <div className="flex items-center gap-1.5 group">
                            <div className="text-sm text-slate-900 dark:text-white font-mono bg-slate-100 dark:bg-slate-900 px-1.5 py-0.5 rounded border border-slate-200 dark:border-slate-700 inline-block">
                              {u.username || <span className="text-slate-400 dark:text-slate-500 italic">none</span>}
                            </div>
                            <button onClick={() => handleEditClick(u)} className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-accent transition-all p-1 bg-slate-50 dark:bg-slate-700 rounded border border-transparent hover:border-slate-200 dark:hover:border-slate-600">
                              <Edit2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap border-r border-slate-200 dark:border-slate-700">
                        <span className={`px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium border ${u.role === 'admin' ? 'bg-indigo-50 border-indigo-200 text-indigo-700 dark:bg-indigo-900/30 dark:border-indigo-800 dark:text-indigo-400' : 'bg-slate-100 border-slate-200 text-slate-700 dark:bg-slate-800 dark:border-slate-600 dark:text-slate-300'}`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap text-xs text-slate-500 dark:text-slate-400 border-r border-slate-200 dark:border-slate-700">
                        {u.dob ? new Date(u.dob).toLocaleDateString() : <span className="italic opacity-60">Not provided</span>}
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap text-xs text-slate-500 dark:text-slate-400 border-r border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-1">
                          <Calendar className="w-3.5 h-3.5 text-slate-400" />
                          {new Date(u.created_at).toLocaleDateString()}
                        </div>
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap text-right text-sm font-medium border-slate-200 dark:border-slate-700">
                        {user?.id !== u.id && (
                          <button
                            onClick={() => setUserToDelete(u)}
                            className="text-red-500 hover:text-red-700 bg-red-50 hover:bg-red-100 dark:bg-red-900/20 dark:hover:bg-red-900/40 p-1.5 rounded-md transition-colors"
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
          <div className="bg-slate-50 dark:bg-slate-900 px-6 py-3 flex items-center justify-between flex-shrink-0">
            <div className="text-sm text-slate-500 dark:text-slate-400">
              Showing <span className="font-medium text-slate-700 dark:text-slate-300">{Math.min((currentPage - 1) * usersPerPage + 1, sortedUsers.length)}</span> to <span className="font-medium text-slate-700 dark:text-slate-300">{Math.min(currentPage * usersPerPage, sortedUsers.length)}</span> of <span className="font-medium text-slate-700 dark:text-slate-300">{sortedUsers.length}</span> matching users
              {searchQuery && ` (filtered from ${users.length} total)`}
            </div>
            
            <div className="flex items-center gap-2">
              <button
                onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
                disabled={currentPage === 1}
                className="p-1.5 rounded bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                title="Previous Page"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              <span className="text-sm text-slate-600 dark:text-slate-300 font-medium px-2">
                Page {currentPage} of {totalPages}
              </span>
              <button
                onClick={() => setCurrentPage(prev => Math.min(prev + 1, totalPages))}
                disabled={currentPage === totalPages || totalPages === 0}
                className="p-1.5 rounded bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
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
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white dark:bg-slate-900 rounded-xl shadow-xl w-full max-w-md border border-slate-200 dark:border-slate-800 overflow-hidden">
            <div className="p-6">
              <div className="flex items-center gap-3 mb-4 text-red-600 dark:text-red-500">
                <Trash2 className="w-6 h-6" />
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">Delete Account?</h3>
              </div>
              
              <div className="text-sm text-slate-600 dark:text-slate-300 mb-6 space-y-3">
                <p>
                  Are you sure you want to permanently delete the account for <strong className="text-slate-900 dark:text-white">{userToDelete.full_name}</strong>?
                </p>
                <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-100 dark:border-red-900/30 rounded-lg text-red-800 dark:text-red-300">
                  <p className="font-semibold mb-1">This will permanently delete:</p>
                  <ul className="list-disc pl-5 space-y-1">
                    <li>The user account itself</li>
                    <li>ALL chat history and messages</li>
                    <li>ALL uploaded documents and files</li>
                  </ul>
                  <p className="mt-2 font-bold">This action cannot be undone.</p>
                </div>
                {deleteError && (
                  <p className="text-red-500 font-medium text-center mt-2">{deleteError}</p>
                )}
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  onClick={() => {
                    setUserToDelete(null);
                    setDeleteError('');
                  }}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg transition-colors disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmDeleteUser}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-lg shadow-sm transition-colors flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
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
