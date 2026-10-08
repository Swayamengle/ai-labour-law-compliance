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
  refreshActiveDocuments: (overrideChatId?: number) => Promise<void>;
  attachDocument: (documentId: number) => Promise<void>;
  detachDocument: (documentId: number) => Promise<void>;
  deleteChat: (chatId: number) => Promise<void>;
  composerInputs: Record<string, string>;
  setComposerInput: (chatId: number | null, text: string | ((prev: string) => string)) => void;
  getComposerInput: (chatId: number | null) => string;
  typingMessageId: number | string | null;
  setTypingMessageId: (id: number | string | null) => void;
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
  const [typingMessageId, setTypingMessageId] = useState<number | string | null>(null);

  const { chatId: urlChatId } = useParams<{ chatId?: string }>();
  const navigate = useNavigate();
  const currentRequestId = useRef(0);

  const { isAuthenticated } = useAuth();

  const setActiveChatId = useCallback((id: number | null) => {
    if (id) {
      navigate(`/app/${id}`, { replace: true });
    } else {
      navigate(`/app`, { replace: true });
    }
  }, [navigate]);

  const setComposerInput = useCallback((id: number | null, textOrUpdater: string | ((prev: string) => string)) => {
    const key = id === null ? 'new' : id.toString();
    setComposerInputs(prev => {
      const current = prev[key] || '';
      const nextValue = typeof textOrUpdater === 'function' ? textOrUpdater(current) : textOrUpdater;
      return { ...prev, [key]: nextValue };
    });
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

      const sortedData = [...data].sort((a, b) => {
        const isAEmpty = !a.last_message_at && a.title === 'New Analysis';
        const isBEmpty = !b.last_message_at && b.title === 'New Analysis';
        if (isAEmpty && !isBEmpty) return -1;
        if (!isAEmpty && isBEmpty) return 1;
        return 0;
      });

      if (sortedData.length === 0 && !urlChatId) {
        const newChat = await chatApi.createChat("New Analysis");
        setChats([newChat]);
        setActiveChatId(newChat.id);
      } else if (sortedData.length > 0 && !urlChatId) {
        setChats(sortedData);
        setActiveChatId(sortedData[0].id);
      } else {
        setChats(sortedData);
      }
    } catch (error) {
      console.error("Failed to list chats", error);
    } finally {
      setIsLoadingChats(false);
    }
  }, [isAuthenticated, urlChatId, setActiveChatId]);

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
      
      setTypingMessageId(prevId => {
        if (prevId && !chatDetails.messages.some((m: Message) => m.id === prevId)) {
          return null;
        }
        return prevId;
      });

      try {
        const docs = await documentApi.getActiveDocumentForChat(targetId);
        if (reqId !== currentRequestId.current) return;
        setActiveChatDocuments(docs);
      } catch (docErr) {
        if (reqId !== currentRequestId.current) return;
        console.warn("Failed to fetch documents for chat", docErr);
        if (!isPolling) setActiveChatDocuments([]);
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

  const refreshActiveDocuments = useCallback(async (overrideChatId?: number) => {
    const targetId = overrideChatId || activeChatId;
    if (!targetId) return;

    try {
      const docs = await documentApi.getActiveDocumentForChat(targetId);
      setActiveChatDocuments(docs);
    } catch (error) {
      console.warn(`Failed to fetch documents for chat ${targetId}`, error);
    }
  }, [activeChatId]);

  useEffect(() => {
    // Immediately clear state when active chat changes
    setActiveChatMessages([]);
    setActiveChatDocuments([]);
    currentRequestId.current += 1;
    refreshActiveChat(false);
  }, [activeChatId, refreshActiveChat]);

  const createNewChat = async () => {
    const existingEmpty = chats.find(c => !c.last_message_at && c.title === 'New Analysis');
    if (existingEmpty) {
      if (activeChatId === existingEmpty.id) {
        setNewAnalysisToastVisible(true);
        setTimeout(() => setNewAnalysisToastVisible(false), 3000);
      } else {
        setActiveChatId(existingEmpty.id);
      }
      return;
    }

    try {
      const newChat = await chatApi.createChat("New Analysis");
      setChats(prev => [newChat, ...prev]);
      setActiveChatId(newChat.id);
    } catch (error) {
      console.error("Failed to create chat", error);
    }
  };

  const renameChat = async (chatId: number, title: string) => {
    // Optimistic update
    setChats(prev => {
      const updated = prev.map(c => c.id === chatId ? { ...c, title } : c);
      return updated.sort((a, b) => {
        const isAEmpty = !a.last_message_at && a.title === 'New Analysis';
        const isBEmpty = !b.last_message_at && b.title === 'New Analysis';
        if (isAEmpty && !isBEmpty) return -1;
        if (!isAEmpty && isBEmpty) return 1;

        const dateA = new Date(a.last_message_at || a.created_at).getTime();
        const dateB = new Date(b.last_message_at || b.created_at).getTime();
        return dateB - dateA;
      });
    });
    try {
      await chatApi.renameChat(chatId, title);
    } catch (error) {
      console.error("Failed to rename chat", error);
      await fetchChats(); // Revert on failure
    }
  };

  const sendMessage = async (message: string) => {
    if (!activeChatId) return;

    const isFirstMessage = activeChatMessages.length === 0;

    const tempUserMessage: Message = {
      id: Date.now(), // temporary
      chat_id: activeChatId,
      role: 'user',
      content: message,
      created_at: new Date().toISOString(),
    };
    const tempAssistantMessage: Message = {
      id: Date.now() + 1, // temporary
      chat_id: activeChatId,
      role: 'assistant',
      content: '', // empty initially
      created_at: new Date().toISOString(),
      isGenerating: true,
    };
    setActiveChatMessages(prev => [...prev, tempUserMessage, tempAssistantMessage]);

    // Optimistically move chat and update title if first message
    setChats(prev => {
      const chatIndex = prev.findIndex(c => c.id === activeChatId);
      if (chatIndex === -1) return prev;

      const updatedChats = [...prev];
      const chatToMove = { ...updatedChats[chatIndex] };

      if (isFirstMessage) {
        let cleanTitle = message.trim().replace(/\n/g, " ");
        if (cleanTitle.length > 50) cleanTitle = cleanTitle.substring(0, 47) + "...";
        chatToMove.title = cleanTitle;
      }
      chatToMove.last_message_at = new Date().toISOString();

      updatedChats.splice(chatIndex, 1);

      const newChats = [chatToMove, ...updatedChats];

      return newChats.sort((a, b) => {
        const isAEmpty = !a.last_message_at && a.title === 'New Analysis';
        const isBEmpty = !b.last_message_at && b.title === 'New Analysis';
        if (isAEmpty && !isBEmpty) return -1;
        if (!isAEmpty && isBEmpty) return 1;

        const dateA = new Date(a.last_message_at || a.created_at).getTime();
        const dateB = new Date(b.last_message_at || b.created_at).getTime();
        return dateB - dateA;
      });
    });

    try {
      const response = await chatApi.sendMessage(activeChatId, message);

      const assistantMessage: Message = {
        id: (response as any).message_id || Date.now() + 1,
        chat_id: activeChatId,
        role: 'assistant',
        content: response.content,
        created_at: response.created_at,
        sources: response.sources,
        response_metadata: {
          mode: (response as any).mode
        }
      };

      setTypingMessageId(assistantMessage.id);

      setActiveChatMessages(prev => {
        const filtered = prev.filter(m => m.id !== tempAssistantMessage.id);
        if (filtered.some(m => m.id === assistantMessage.id)) {
          return filtered;
        }
        return [...filtered, assistantMessage];
      });

      if (isFirstMessage) {
        await fetchChats();
      }

      await refreshActiveChat(true, activeChatId);
    } catch (error) {
      console.error("Failed to send message", error);
      setActiveChatMessages(prev => prev.filter(m => m.id !== tempUserMessage.id && m.id !== tempAssistantMessage.id));
    }
  };

  const attachDocument = async (documentId: number) => {
    if (!activeChatId) return;
    try {
      await documentApi.attachDocumentToChat(activeChatId, documentId);
      await refreshActiveChat(true, activeChatId);
    } catch (error) {
      console.error("Failed to attach document", error);
    }
  };

  const detachDocument = async (documentId: number) => {
    if (!activeChatId) return;
    try {
      await documentApi.detachDocumentFromChat(activeChatId, documentId);
      await refreshActiveChat(true, activeChatId);
    } catch (error) {
      console.error("Failed to detach document from chat", error);
    }
  }

  const deleteChat = async (chatId: number) => {
    try {
      await chatApi.deleteChat(chatId);

      const newChats = chats.filter(c => c.id !== chatId);

      if (newChats.length === 0) {
        currentRequestId.current += 1;
        const newChat = await chatApi.createChat("New Analysis");
        setChats([newChat]);
        setActiveChatId(newChat.id);
      } else if (activeChatId === chatId) {
        currentRequestId.current += 1;
        setChats(newChats);
        setActiveChatId(newChats[0].id);
      } else {
        setChats(newChats);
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
    refreshActiveDocuments,
    attachDocument,
    detachDocument,
    deleteChat,
    composerInputs,
    setComposerInput,
    getComposerInput,
    typingMessageId,
    setTypingMessageId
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
