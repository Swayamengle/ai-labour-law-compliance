import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Chat, Message, ChatDocument } from '../types';
import { chatApi } from '../api/chat';
import { documentApi } from '../api/document';
import { useAuth } from './AuthContext';

interface ChatContextType {
  chats: Chat[];
  activeChatId: number | null;
  activeChatMessages: Message[];
  activeChatDocuments: ChatDocument[];
  isLoadingChats: boolean;
  isLoadingMessages: boolean;
  newAnalysisToastVisible: boolean;
  setActiveChatId: (id: number | null) => void;
  createNewChat: () => Promise<void>;
  renameChat: (chatId: number, title: string) => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  fetchChats: () => Promise<void>;
  refreshActiveChat: (isPolling?: boolean, overrideChatId?: number) => Promise<void>;
  attachDocument: (documentId: number, documentName?: string) => Promise<void>;
  detachDocument: (documentId: number) => Promise<void>;
  deleteChat: (chatId: number) => Promise<void>;
  composerInputs: Record<string, string>;
  setComposerInput: (chatId: number | null, text: string) => void;
  getComposerInput: (chatId: number | null) => string;
}

const ChatContext = createContext<ChatContextType | undefined>(undefined);

export const ChatProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [chats, setChats] = useState<Chat[]>([]);
  const [activeChatId, setActiveChatIdState] = useState<number | null>(null);
  const [activeChatMessages, setActiveChatMessages] = useState<Message[]>([]);
  const [activeChatDocuments, setActiveChatDocuments] = useState<ChatDocument[]>([]);
  const [isLoadingChats, setIsLoadingChats] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [newAnalysisToastVisible, setNewAnalysisToastVisible] = useState(false);
  const [composerInputs, setComposerInputs] = useState<Record<string, string>>({});
  
  const { chatId: urlChatId } = useParams<{ chatId?: string }>();
  const navigate = useNavigate();
  const currentRequestId = useRef(0);

  const { isAuthenticated } = useAuth();

  const setActiveChatId = useCallback((id: number | null) => {
    if (id) {
      navigate(`/app/${id}`);
    } else {
      navigate(`/app`);
    }
  }, [navigate]);

  const setComposerInput = useCallback((id: number | null, text: string) => {
    const key = id === null ? 'new' : id.toString();
    setComposerInputs(prev => ({ ...prev, [key]: text }));
  }, []);

  const getComposerInput = useCallback((id: number | null) => {
    const key = id === null ? 'new' : id.toString();
    return composerInputs[key] || '';
  }, [composerInputs]);

  useEffect(() => {
    const id = urlChatId ? parseInt(urlChatId, 10) : null;
    setActiveChatIdState(id);
  }, [urlChatId]);

  const fetchChats = useCallback(async () => {
    if (!isAuthenticated) return;
    setIsLoadingChats(true);
    try {
      const data = await chatApi.listChats();
      setChats(data);
    } catch (error) {
      console.error("Failed to list chats", error);
    } finally {
      setIsLoadingChats(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated) {
      setChats([]);
      setActiveChatIdState(null);
      setActiveChatMessages([]);
      setActiveChatDocuments([]);
    } else {
      fetchChats();
    }
  }, [isAuthenticated, fetchChats]);

  const refreshActiveChat = useCallback(async (isPolling = false, overrideChatId?: number) => {
    const targetId = overrideChatId || activeChatId;
    if (!targetId) {
      setActiveChatMessages([]);
      setActiveChatDocuments([]);
      setIsLoadingMessages(false);
      return;
    }
    
    const reqId = ++currentRequestId.current;
    
    if (!isPolling) {
      setIsLoadingMessages(true);
    }
    
    try {
      const chatDetails = await chatApi.getChat(targetId);
      if (reqId !== currentRequestId.current) return;
      setActiveChatMessages(chatDetails.messages);
      
      try {
         const docs = await documentApi.getActiveDocumentForChat(targetId);
         if (reqId !== currentRequestId.current) return;
         setActiveChatDocuments(docs);
      } catch (docErr) {
         if (reqId !== currentRequestId.current) return;
         console.warn("Failed to fetch documents for chat", docErr);
         setActiveChatDocuments([]);
      }
    } catch (error) {
      if (reqId !== currentRequestId.current) return;
      console.error(`Failed to fetch chat ${targetId}`, error);
      if ((error as any)?.response?.status === 404 || (error as any)?.response?.status === 403) {
         navigate('/app', { replace: true });
      }
    } finally {
      if (reqId === currentRequestId.current && !isPolling) {
        setIsLoadingMessages(false);
      }
    }
  }, [activeChatId, navigate]);

  useEffect(() => {
    // Immediately clear state when active chat changes
    setActiveChatMessages([]);
    setActiveChatDocuments([]);
    currentRequestId.current += 1;
    refreshActiveChat(false);
  }, [activeChatId, refreshActiveChat]);

  const createNewChat = async () => {
    if (activeChatId === null) {
      // Already in new analysis
      setNewAnalysisToastVisible(true);
      setTimeout(() => setNewAnalysisToastVisible(false), 3000);
      return;
    }
    
    setActiveChatId(null);
    setActiveChatMessages([]);
    setActiveChatDocuments([]);
    setIsLoadingMessages(false);
  };

  const renameChat = async (chatId: number, title: string) => {
    // Optimistic update
    setChats(prev => prev.map(c => c.id === chatId ? { ...c, title } : c));
    try {
      await chatApi.renameChat(chatId, title);
    } catch (error) {
      console.error("Failed to rename chat", error);
      await fetchChats(); // Revert on failure
    }
  };

  const sendMessage = async (message: string) => {
    let targetChatId = activeChatId;
    let isFirstMessage = false;
    let isNewChat = false;

    if (!targetChatId) {
      // Lazy creation
      try {
        const newChat = await chatApi.createChat();
        setChats(prev => [newChat, ...prev]);
        targetChatId = newChat.id;
        
        setComposerInputs(prev => {
          if (prev['new']) {
            return { ...prev, [newChat.id.toString()]: prev['new'], 'new': '' };
          }
          return prev;
        });
        
        isFirstMessage = true;
        isNewChat = true;
      } catch (error) {
        console.error("Failed to create chat", error);
        return;
      }
    } else {
      isFirstMessage = activeChatMessages.length === 0;
    }

    const tempMessage: Message = {
      id: Date.now(), // temporary
      chat_id: targetChatId,
      role: 'user',
      content: message,
      created_at: new Date().toISOString(),
    };
    setActiveChatMessages(prev => [...prev, tempMessage]);

    try {
      await chatApi.sendMessage(targetChatId, message);
      
      if (isNewChat) {
        setActiveChatId(targetChatId);
      }
      
      if (isFirstMessage) {
        await fetchChats();
      } 
      
      if (!isNewChat) {
        await refreshActiveChat(false, targetChatId);
      }
    } catch (error) {
      console.error("Failed to send message", error);
      setActiveChatMessages(prev => prev.filter(m => m.id !== tempMessage.id));
    }
  };
  
  const attachDocument = async (documentId: number, documentName?: string) => {
      let targetChatId = activeChatId;
      let isNewChat = false;
      if (!targetChatId) {
          try {
              let title: string | undefined = undefined;
              if (documentName) {
                // Remove extension
                title = documentName.replace(/\.[^/.]+$/, "");
              }
              const newChat = await chatApi.createChat(title);
              setChats(prev => [newChat, ...prev]);
              targetChatId = newChat.id;
              
              setComposerInputs(prev => {
                if (prev['new']) {
                  return { ...prev, [newChat.id.toString()]: prev['new'], 'new': '' };
                }
                return prev;
              });

              isNewChat = true;
          } catch(error) {
              console.error("Failed to create chat", error);
              return;
          }
      }
      try {
          await documentApi.attachDocumentToChat(targetChatId, documentId);
          if (isNewChat) {
              setActiveChatId(targetChatId);
          } else {
              await refreshActiveChat(false, targetChatId);
          }
      } catch(error) {
          console.error("Failed to attach document to chat", error);
      }
  }

  const detachDocument = async (documentId: number) => {
      if (!activeChatId) return;
      try {
          await documentApi.detachDocumentFromChat(activeChatId, documentId);
          await refreshActiveChat(false, activeChatId);
      } catch(error) {
          console.error("Failed to detach document from chat", error);
      }
  }

  const deleteChat = async (chatId: number) => {
    try {
      await chatApi.deleteChat(chatId);
      
      setChats(prev => prev.filter(c => c.id !== chatId));
      
      if (activeChatId === chatId) {
        currentRequestId.current += 1;
        createNewChat();
      }
    } catch (error) {
      console.error("Failed to delete chat", error);
    }
  };

  const value = {
    chats,
    activeChatId,
    activeChatMessages,
    activeChatDocuments,
    isLoadingChats,
    isLoadingMessages,
    newAnalysisToastVisible,
    setActiveChatId,
    createNewChat,
    renameChat,
    sendMessage,
    fetchChats,
    refreshActiveChat,
    attachDocument,
    detachDocument,
    deleteChat,
    composerInputs,
    setComposerInput,
    getComposerInput
  };

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>;
};

export const useChat = () => {
  const context = useContext(ChatContext);
  if (context === undefined) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
};
