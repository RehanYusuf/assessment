import { useState } from 'react';
import { Message, ChatResponse } from '@/lib/types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function useChat() {
  const [isLoading, setIsLoading] = useState(false);
  
  const sendMessage = async (messages: Message[]): Promise<ChatResponse> => {
    setIsLoading(true);
    
    try {
      const response = await fetch(`${API_URL}/api/v1/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          messages: messages.map(m => ({
            role: m.role,
            content: m.content,
          })),
        }),
      });
      
      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } finally {
      setIsLoading(false);
    }
  };
  
  return { sendMessage, isLoading };
}