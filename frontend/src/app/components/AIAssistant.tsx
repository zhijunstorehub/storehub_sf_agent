'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { 
  X, 
  Send, 
  Bot, 
  User, 
  ChevronRight,
  Database,
  Info,
  Loader,
  GripVertical
} from 'lucide-react';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  metadata?: {
    suggestions?: string[];
    actions?: Array<{
      label: string;
      action: string;
      data?: Record<string, unknown>;
    }>;
    dataPreview?: Record<string, unknown>;
  };
}

interface AIAssistantProps {
  currentContext?: {
    page: string;
    objectName?: string;
    fieldName?: string;
  };
  mode?: 'sidepanel' | 'floating' | 'bottomdrawer';
}

const AIAssistant: React.FC<AIAssistantProps> = ({ currentContext, mode = 'sidepanel' }) => {
  const router = useRouter();
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session_${Date.now()}`);
  const [panelWidth, setPanelWidth] = useState(600);
  const [isResizing, setIsResizing] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const resizeRef = useRef<HTMLDivElement>(null);

  // Load conversation history from localStorage
  const loadConversationHistory = useCallback(() => {
    try {
      const savedHistory = localStorage.getItem(`ai_conversation_${sessionId}`);
      if (savedHistory) {
        const history = JSON.parse(savedHistory);
        setMessages(history.map((msg: Record<string, unknown>) => ({
          ...msg,
          timestamp: new Date(msg.timestamp as string)
        })));
      }
    } catch (error) {
      console.error('Failed to load conversation history:', error);
    }
  }, [sessionId]);

  // Load conversation history on mount
  useEffect(() => {
    loadConversationHistory();
  }, [loadConversationHistory]);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Handle panel resizing
  const handleMouseDown = (e: React.MouseEvent) => {
    setIsResizing(true);
    e.preventDefault();
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizing) return;
      
      // For side panel, calculate width from the right edge
      const newWidth = window.innerWidth - e.clientX;
      const minWidth = 400;
      const maxWidth = window.innerWidth * 0.6;
      
      setPanelWidth(Math.max(minWidth, Math.min(maxWidth, newWidth)));
    };

    const handleMouseUp = () => {
      setIsResizing(false);
    };

    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

  // Focus input when sidebar opens
  useEffect(() => {
    if (isOpen && inputRef.current) {
      inputRef.current.focus();
    }
  }, [isOpen]);

  // Initialize with welcome message if no conversation history exists
  useEffect(() => {
    if (messages.length === 0) {
      const welcomeMessage: Message = {
        id: 'welcome',
        type: 'assistant',
        content: `Hello! I'm your metadata assistant. I can help you understand your Salesforce data structures, relationships, and business context.

${currentContext?.objectName ? 
  `I see you're currently viewing the ${currentContext.objectName} object. Feel free to ask me anything about it!` : 
  'Ask me anything about your metadata - from simple field definitions to complex relationship analysis.'
}`,
        timestamp: new Date(),
        metadata: {
          suggestions: [
            'What are the most important fields in Account?',
            'Show me objects related to Opportunity',
            'Which fields are required for Lead conversion?',
            'How does the sales process flow through objects?'
          ]
        }
      };
      setMessages([welcomeMessage]);
    }
  }, [currentContext?.objectName, messages.length]);

  const saveConversationHistory = (newMessages: Message[]) => {
    localStorage.setItem(`ai_conversation_${sessionId}`, JSON.stringify(newMessages));
  };

  const processUserQuery = async (query: string): Promise<Message> => {
    setIsLoading(true);
    
    try {
      // Build context for the AI
      const context = {
        currentPage: currentContext?.page,
        currentObject: currentContext?.objectName,
        currentField: currentContext?.fieldName,
        conversationHistory: messages.slice(-5) // Last 5 messages for context
      };

      const response = await fetch('/api/ai/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query,
          context,
          sessionId,
          includeDataSamples: true
        })
      });

      if (!response.ok) {
        throw new Error('Failed to get AI response');
      }

      const result = await response.json();
      
      return {
        id: `assistant_${Date.now()}`,
        type: 'assistant',
        content: result.content,
        timestamp: new Date(),
        metadata: {
          suggestions: result.suggestions,
          actions: result.actions,
          dataPreview: result.dataPreview
        }
      };
    } catch (error) {
      console.error('Error processing query:', error);
      
      let errorMessage = "I'm sorry, I encountered an error processing your request.";
      
      if (error instanceof Error) {
        if (error.message.includes('Failed to fetch') || error.message.includes('fetch')) {
          errorMessage = "Unable to connect to the AI service. The backend server may not be running.";
        } else if (error.message.includes('Failed to get AI response')) {
          errorMessage = "The AI service returned an error. Please try again.";
        }
      }
      
      // Provide contextual suggestions based on error type
      let suggestions: string[] = [];
      if (error.name === 'AbortError' || errorMessage.includes('timed out')) {
        suggestions = [
          "What are the most important fields in Account?",
          "Show me objects related to Opportunity",
          "Find fields with 'name' in the description"
        ];
      } else if (errorMessage.includes('backend server')) {
        suggestions = [
          "What metadata is available in my org?",
          "Show me all Salesforce objects",
          "Help me understand field relationships"
        ];
      } else {
        suggestions = [
          "What are the required fields for Lead conversion?",
          "How does the sales process flow through objects?",
          "Find fields that need review in Account"
        ];
      }

      return {
        id: `assistant_${Date.now()}`,
        type: 'assistant',
        content: errorMessage,
        timestamp: new Date(),
        metadata: {
          suggestions
        }
      };
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: `user_${Date.now()}`,
      type: 'user',
      content: inputValue.trim(),
      timestamp: new Date()
    };

    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInputValue('');

    // Get AI response
    const assistantResponse = await processUserQuery(userMessage.content);
    const updatedMessages = [...newMessages, assistantResponse];
    setMessages(updatedMessages);
    saveConversationHistory(updatedMessages);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    setInputValue(suggestion);
    inputRef.current?.focus();
  };

  const handleActionClick = (action: { label: string; action: string; data?: Record<string, unknown> }) => {
    // Handle different action types
    switch (action.action) {
      case 'navigate':
        const url = action.data?.url as string;
        if (url) {
          console.log('Original URL:', url);
          // Validate and fix URLs to use our app routes
          const fixedUrl = fixNavigationUrl(url);
          console.log('Fixed URL:', fixedUrl);
          if (fixedUrl.startsWith('/')) {
            // Internal navigation using Next.js router
            console.log('Navigating to:', fixedUrl);
            router.push(fixedUrl);
          } else {
            // External URL - open in new tab
            console.log('Opening external URL:', fixedUrl);
            window.open(fixedUrl, '_blank');
          }
        }
        break;
      case 'copy':
        const textToCopy = action.data?.text as string || '';
        navigator.clipboard.writeText(textToCopy).then(() => {
          console.log('Copied to clipboard:', textToCopy);
        }).catch(err => {
          console.error('Failed to copy to clipboard:', err);
        });
        break;
      case 'search':
        const searchTerm = action.data?.searchTerm as string;
        const searchType = action.data?.searchType as string || 'fields';
        if (searchTerm) {
          console.log('Performing global search:', searchTerm);
          performGlobalSearch(searchTerm, searchType);
        }
        break;
      case 'expand':
        // Add expanded view logic
        break;
      default:
        console.log('Unknown action:', action);
    }
  };

  // Function to fix AI-generated URLs to match our app structure
  const fixNavigationUrl = (url: string): string => {
    // Convert common Salesforce/Lightning URLs to our app routes
    if (url.includes('lightning/o/') || url.includes('/objects/')) {
      // Extract object name from various URL patterns
      const objectMatch = url.match(/(?:lightning\/o\/|objects\/)([^\/]+)/);
      if (objectMatch) {
        const objectName = objectMatch[1];
        return `/platform/salesforce/objects/${objectName}`;
      }
    }
    
    // Convert specific object patterns
    if (url.includes('/Account') || url.includes('Account/list')) {
      return '/platform/salesforce/objects/Account';
    }
    if (url.includes('/Contact') || url.includes('Contact/list')) {
      return '/platform/salesforce/objects/Contact';
    }
    if (url.includes('/Opportunity') || url.includes('Opportunity/list')) {
      return '/platform/salesforce/objects/Opportunity';
    }
    if (url.includes('/Lead') || url.includes('Lead/list')) {
      return '/platform/salesforce/objects/Lead';
    }
    if (url.includes('/Order') || url.includes('Order/list')) {
      return '/platform/salesforce/objects/Order';
    }
    if (url.includes('/Quote') || url.includes('Quote/list')) {
      return '/platform/salesforce/objects/Quote';
    }
    if (url.includes('/Product2') || url.includes('Product2/list')) {
      return '/platform/salesforce/objects/Product2';
    }
    
    // Platform routes
    if (url.includes('/platform/salesforce') && !url.startsWith('/platform/salesforce')) {
      return '/platform/salesforce/objects';
    }
    
    // If it's already a valid internal route, return as-is
    if (url.startsWith('/platform/') || url.startsWith('/dashboard') || url.startsWith('/settings')) {
      return url;
    }
    
    // Default fallback to objects page
    return '/platform/salesforce/objects';
  };

  const performGlobalSearch = async (searchTerm: string, searchType: string = 'fields') => {
    try {
      console.log('Executing global search for:', searchTerm);
      
      const response = await fetch('/api/search/global', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          search_term: searchTerm,
          search_type: searchType,
          limit: 20
        }),
      });

      if (response.ok) {
        const searchResults = await response.json();
        console.log('Search results:', searchResults);
        
        // Create a new message with search results
        const searchMessage: Message = {
          id: `search_${Date.now()}`,
          type: 'assistant',
          content: formatSearchResults(searchResults),
          timestamp: new Date(),
          metadata: {
            suggestions: [
              "Show me more details about these results",
              "Search for something else",
              "Filter by object type"
            ],
            actions: searchResults.results.slice(0, 3).map((result: any) => ({
              label: `View ${result.field_name || result.object_name}`,
              action: "navigate",
              data: { url: result.url }
            }))
          }
        };
        
        const updatedMessages = [...messages, searchMessage];
        setMessages(updatedMessages);
        saveConversationHistory(updatedMessages);
        
      } else {
        console.error('Search failed:', response.statusText);
        addErrorMessage('Search failed. Please try again.');
      }
    } catch (error) {
      console.error('Search error:', error);
      addErrorMessage('Unable to perform search. Please check your connection.');
    }
  };

  const formatSearchResults = (searchResults: any): string => {
    const { search_term, total_found, results } = searchResults;
    
    if (total_found === 0) {
      return `No results found for "${search_term}". Try using different search terms or check for typos.`;
    }
    
    let formatted = `Found **${total_found} results** for "${search_term}":\n\n`;
    
    // Group by type
    const fields = results.filter((r: any) => r.type === 'field');
    const objects = results.filter((r: any) => r.type === 'object');
    
    if (fields.length > 0) {
      formatted += `**Fields (${fields.length}):**\n`;
      fields.slice(0, 5).forEach((field: any) => {
        formatted += `• **${field.field_name}** (${field.object_name}) - ${field.field_type}\n`;
        if (field.description) {
          formatted += `  ${field.description.substring(0, 100)}${field.description.length > 100 ? '...' : ''}\n`;
        }
      });
      if (fields.length > 5) {
        formatted += `  ... and ${fields.length - 5} more fields\n`;
      }
      formatted += '\n';
    }
    
    if (objects.length > 0) {
      formatted += `**Objects (${objects.length}):**\n`;
      objects.forEach((obj: any) => {
        formatted += `• **${obj.object_name}** - ${obj.total_fields} fields (${obj.custom_fields} custom)\n`;
      });
    }
    
    return formatted;
  };

  const addErrorMessage = (errorText: string) => {
    const errorMessage: Message = {
      id: `error_${Date.now()}`,
      type: 'assistant',
      content: errorText,
      timestamp: new Date()
    };
    
    const updatedMessages = [...messages, errorMessage];
    setMessages(updatedMessages);
    saveConversationHistory(updatedMessages);
  };

  const formatTimestamp = (timestamp: Date) => {
    return timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const toggleSidebar = () => {
    setIsOpen(!isOpen);
  };

  return (
    <>
      {/* Floating Toggle Button */}
      <button
        onClick={toggleSidebar}
        className={`ai-assistant-toggle ${isOpen ? 'panel-open' : ''}`}
        title={isOpen ? "Close AI Assistant" : "Open AI Assistant"}
      >
        <Bot size={24} />
      </button>

      {/* AI Assistant Side Panel */}
      <div 
        className={`ai-assistant-sidepanel ${isOpen ? 'open' : ''}`}
        style={{ width: `${panelWidth}px` }}
      >
            {/* Resize Handle */}
            <div 
              ref={resizeRef}
              className="resize-handle"
              onMouseDown={handleMouseDown}
            >
              <GripVertical size={16} />
            </div>
            
            <div className="ai-assistant-header">
              <div className="ai-assistant-title">
                <Bot size={20} />
                <span>AI Metadata Assistant</span>
              </div>
              <button onClick={toggleSidebar} className="ai-assistant-close">
                <X size={18} />
              </button>
            </div>

        <div className="ai-assistant-content">
          <div className="ai-assistant-messages">
            {messages.map((message) => (
              <div key={message.id} className={`message ${message.type}`}>
                <div className="message-header">
                  <div className="message-avatar">
                    {message.type === 'user' ? <User size={16} /> : <Bot size={16} />}
                  </div>
                  <span className="message-time">{formatTimestamp(message.timestamp)}</span>
                </div>
                
                <div className="message-content">
                  <div 
                    className="message-text"
                    dangerouslySetInnerHTML={{
                      __html: formatMessageContent(message.content)
                    }}
                  />
                  
                  {/* Data Preview */}
                  {message.metadata?.dataPreview && (
                    <div className="data-preview">
                      <div className="data-preview-header">
                        <Database size={14} />
                        <span>Data Sample</span>
                      </div>
                      <div className="data-preview-content">
                        <pre>{JSON.stringify(message.metadata.dataPreview, null, 2)}</pre>
                      </div>
                    </div>
                  )}
                  
                  {/* Action Buttons */}
                  {message.metadata?.actions && (
                    <div className="message-actions">
                      {message.metadata.actions.map((action, index) => (
                        <button
                          key={index}
                          onClick={() => handleActionClick(action)}
                          className="action-button"
                        >
                          <span>{action.label}</span>
                          <ChevronRight size={14} />
                        </button>
                      ))}
                    </div>
                  )}
                  
                  {/* Suggestions */}
                  {message.metadata?.suggestions && (
                    <div className="message-suggestions">
                      <div className="suggestions-header">Try asking:</div>
                      {message.metadata.suggestions.map((suggestion, index) => (
                        <button
                          key={index}
                          onClick={() => handleSuggestionClick(suggestion)}
                          className="suggestion-chip"
                        >
                          {suggestion}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="message assistant">
                <div className="message-header">
                  <div className="message-avatar">
                    <Bot size={16} />
                  </div>
                </div>
                <div className="message-content">
                  <div className="loading-indicator">
                    <Loader size={16} className="spinning" />
                    <span>Analyzing your metadata...</span>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          <div className="ai-assistant-input">
            <div className="input-container">
              <input
                ref={inputRef}
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask me anything about your metadata..."
                className="message-input"
                disabled={isLoading}
              />
              <button
                onClick={handleSendMessage}
                disabled={!inputValue.trim() || isLoading}
                className="send-button"
              >
                <Send size={16} />
              </button>
            </div>
            
            {currentContext?.objectName && (
              <div className="context-indicator">
                <Info size={12} />
                <span>Context: {currentContext.objectName}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* No backdrop needed - side panel should be non-intrusive */}
    </>
  );
};

// Helper function to format message content with proper HTML
function formatMessageContent(content: string): string {
  // Replace markdown-style bold with HTML bold
  let formatted = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  
  // Replace bullet points with proper HTML lists
  formatted = formatted.replace(/^\*\s+(.+)$/gm, '<li>$1</li>');
  if (formatted.includes('<li>')) {
    formatted = formatted.replace(/(^|\n)(<li>.*?<\/li>)(\n|$)/gs, '<ul>$2</ul>');
    formatted = formatted.replace(/<\/ul>\s*<ul>/g, ''); // Merge consecutive lists
  }
  
  // Replace line breaks with proper paragraph breaks
  const paragraphs = formatted.split(/\n\s*\n/);
  if (paragraphs.length > 1) {
    formatted = paragraphs.map(p => p.trim()).filter(p => p).map(p => `<p>${p}</p>`).join('');
  } else {
    // If no double line breaks, just replace single breaks with <br>
    formatted = formatted.replace(/\n/g, '<br>');
  }
  
  // Clean up any empty paragraphs
  formatted = formatted.replace(/<p>\s*<\/p>/g, '');
  
  return formatted;
}

export default AIAssistant;