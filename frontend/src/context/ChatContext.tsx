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
  setActiveChatId: (id: number | null) => void;
  createNewChat: (title?: string) => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  fetchChats: () => Promise<void>;
  refreshActiveChat: () => Promise<void>;
  attachDocument: (documentId: number) => Promise<void>;
  detachDocument: (documentId: number) => Promise<void>;
}

const ChatContext = createContext<ChatContextType | undefined>(undefined);

export const ChatProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [chats, setChats] = useState<Chat[]>([]);
  const [activeChatId, setActiveChatIdState] = useState<number | null>(null);
  const [activeChatMessages, setActiveChatMessages] = useState<Message[]>([]);
  const [activeChatDocuments, setActiveChatDocuments] = useState<ChatDocument[]>([]);
  const [isLoadingChats, setIsLoadingChats] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [initialLoadDone, setInitialLoadDone] = useState(false);
  
  const { chatId: urlChatId } = useParams<{ chatId?: string }>();
  const navigate = useNavigate();
  const creationAttempted = useRef(false);

  const { isAuthenticated } = useAuth();

  const setActiveChatId = useCallback((id: number | null) => {
    if (id) {
      navigate(`/app/${id}`);
    } else {
      navigate(`/app`);
    }
  }, [navigate]);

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
      setInitialLoadDone(true);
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
      setInitialLoadDone(false);
    } else {
      fetchChats();
    }
  }, [isAuthenticated, fetchChats]);

  // Auto-create chat if on /app with no chat ID
  useEffect(() => {
    if (initialLoadDone && !urlChatId && !creationAttempted.current) {
      creationAttempted.current = true;
      // We are on /app with no chat selected. Create a new empty chat.
      chatApi.createChat().then(newChat => {
        setChats(prev => [newChat, ...prev]);
        navigate(`/app/${newChat.id}`, { replace: true });
      }).catch(err => console.error("Failed to auto-create chat", err));
    }
  }, [initialLoadDone, urlChatId, navigate]);

  const refreshActiveChat = useCallback(async () => {
    if (!activeChatId) {
      setActiveChatMessages([]);
      setActiveChatDocuments([]);
      return;
    }
    setIsLoadingMessages(true);
    try {
      const chatDetails = await chatApi.getChat(activeChatId);
      setActiveChatMessages(chatDetails.messages);
      
      try {
         const docs = await documentApi.getActiveDocumentForChat(activeChatId);
         setActiveChatDocuments(docs);
      } catch (docErr) {
         console.warn("Failed to fetch documents for chat", docErr);
         setActiveChatDocuments([]);
      }
    } catch (error) {
      console.error(`Failed to fetch chat ${activeChatId}`, error);
      // If we got a 404/403 (unauthorized or deleted), we should clear the URL.
      if ((error as any)?.response?.status === 404 || (error as any)?.response?.status === 403) {
         navigate('/app', { replace: true });
      }
    } finally {
      setIsLoadingMessages(false);
    }
  }, [activeChatId, navigate]);

  useEffect(() => {
    refreshActiveChat();
  }, [refreshActiveChat]);

  const createNewChat = async (title?: string) => {
    if (activeChatId) {
      const isCurrentChatEmpty = activeChatMessages.length === 0 && activeChatDocuments.length === 0;
      if (isCurrentChatEmpty && !title) {
        // Bug 1 Fix: Already inside a completely empty chat, do nothing.
        return;
      }
    }
    
    try {
      const newChat = await chatApi.createChat(title);
      setChats([newChat, ...chats]);
      setActiveChatId(newChat.id);
    } catch (error) {
      console.error("Failed to create chat", error);
    }
  };

  const sendMessage = async (message: string) => {
    if (!activeChatId) return;
    
    // Optimistic UI update
    const tempMessage: Message = {
      id: Date.now(), // temporary
      chat_id: activeChatId,
      role: 'user',
      content: message,
      created_at: new Date().toISOString(),
    };
    setActiveChatMessages(prev => [...prev, tempMessage]);

    try {
      await chatApi.sendMessage(activeChatId, message);
      await refreshActiveChat();
    } catch (error) {
      console.error("Failed to send message", error);
      // Remove optimistic message on fail
      setActiveChatMessages(prev => prev.filter(m => m.id !== tempMessage.id));
    }
  };
  
  const attachDocument = async (documentId: number) => {
      if (!activeChatId) return;
      try {
          await documentApi.attachDocumentToChat(activeChatId, documentId);
          await refreshActiveChat();
      } catch(error) {
          console.error("Failed to attach document to chat", error);
      }
  }

  const detachDocument = async (documentId: number) => {
      if (!activeChatId) return;
      try {
          await documentApi.detachDocumentFromChat(activeChatId, documentId);
          await refreshActiveChat();
      } catch(error) {
          console.error("Failed to detach document from chat", error);
      }
  }

  const value = {
    chats,
    activeChatId,
    activeChatMessages,
    activeChatDocuments,
    isLoadingChats,
    isLoadingMessages,
    setActiveChatId,
    createNewChat,
    sendMessage,
    fetchChats,
    refreshActiveChat,
    attachDocument,
    detachDocument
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
