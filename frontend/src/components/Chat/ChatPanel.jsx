import React, { useState, useEffect, useRef } from 'react';
import { Send, Sparkles, User } from 'lucide-react';

export default function ChatPanel({ onStateUpdate }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [pendingApproval, setPendingApproval] = useState(false);
  const chatEndRef = useRef(null);

  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isThinking) return;

    const userMessage = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setIsThinking(true);

    const lowerMsg = userMessage.toLowerCase();
    const isApprove = pendingApproval && (lowerMsg === 'yes' || lowerMsg === 'proceed' || lowerMsg === 'approve');
    if (pendingApproval) {
      setPendingApproval(false); // clear state regardless of answer
    }

    try {
      const response = await fetch(`${API_URL}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage, thread_id: 'default-thread', approve_tool: isApprove }),
      });

      if (!response.ok) throw new Error('Network error');

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        
        // Normalize CRLF to LF so we can safely split
        buffer = buffer.replace(/\r\n/g, '\n');
        
        // SSE events are delimited by double newlines (\n\n)
        const events = buffer.split('\n\n');
        buffer = events.pop() || ''; // Keep incomplete event in buffer

        for (const eventBlock of events) {
          if (!eventBlock.trim()) continue;
          
          let eventData = '';
          let eventType = 'message'; // default SSE event type
          
          // Parse each line in the SSE event block
          for (const line of eventBlock.split('\n')) {
            if (line.startsWith('data: ')) {
              // Accumulate multi-line data fields
              eventData += (eventData ? '\n' : '') + line.slice(6);
            } else if (line.startsWith('event: ')) {
              eventType = line.slice(7).trim();
            }
            // id: lines are intentionally ignored for now
          }
          
          if (!eventData.trim()) continue;

          try {
            const parsed = JSON.parse(eventData);
            
            // Handle error events from the backend
            if (eventType === 'error') {
              setMessages((prev) => [...prev, { role: 'system', content: parsed.message || 'An unknown error occurred.' }]);
              continue;
            }

            // Handle human-in-the-loop interruption flag
            if (eventType === 'interrupt' || parsed.requires_approval) {
              setMessages((prev) => [...prev, { role: 'system', content: parsed.message }]);
              setPendingApproval(true);
              continue;
            }

            // Unpack LangGraph node wrapping (e.g., {"agent": {...}})
            const nodeUpdate = Object.values(parsed)[0];
            if (!nodeUpdate) continue;

            if (onStateUpdate && (nodeUpdate.ui_tasks || nodeUpdate.ui_calendar_events)) {
              onStateUpdate(nodeUpdate);
            }

            if (nodeUpdate.messages && nodeUpdate.messages.length > 0) {
              const finalMsg = nodeUpdate.messages[nodeUpdate.messages.length - 1];
              console.log("[Chat Debug] Message received:", JSON.stringify(finalMsg));
              
              // Accept AI messages with non-empty content (type could be 'ai' or 'AIMessage')
              const isAI = finalMsg.type === 'ai' || finalMsg.type === 'AIMessage';
              if (isAI && finalMsg.content && finalMsg.content.trim()) {
                setMessages((prev) => [...prev, { role: 'assistant', content: finalMsg.content }]);
              }
            }
          } catch (err) {
            console.error("Error parsing stream chunk:", err, "Raw data:", eventData);
          }
        }
      }
    } catch (error) {
      setMessages((prev) => [...prev, { role: 'system', content: 'Failed to communicate with agent.' }]);
    } finally {
      setIsThinking(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white">
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`flex items-start gap-2.5 max-w-[85%] p-3 rounded-xl ${
              msg.role === 'user' 
                ? 'bg-blue-600 text-white rounded-tr-none' 
                : msg.role === 'system'
                  ? 'bg-amber-100 text-amber-800 rounded-tl-none border border-amber-200'
                  : 'bg-gray-100 text-gray-800 rounded-tl-none'
            }`}>
              {msg.role === 'assistant' && <Sparkles className="w-4 h-4 mt-1 text-blue-600 shrink-0" />}
              <span className="text-sm whitespace-pre-wrap">{msg.content}</span>
              {msg.role === 'user' && <User className="w-4 h-4 mt-1 text-blue-200 shrink-0" />}
            </div>
          </div>
        ))}
        {isThinking && (
          <div className="flex justify-start">
            <div className="bg-gray-100 text-gray-500 text-sm p-3 rounded-xl rounded-tl-none flex items-center gap-2">
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.2s]" />
              <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.4s]" />
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <form onSubmit={handleSend} className="p-4 border-t border-gray-100 bg-gray-50 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask your assistant to manage emails, tasks or events..."
          className="flex-1 px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white text-sm text-gray-800"
          disabled={isThinking}
        />
        <button
          type="submit"
          className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
          disabled={isThinking}
        >
          <Send className="w-5 h-5" />
        </button>
      </form>
    </div>
  );
}