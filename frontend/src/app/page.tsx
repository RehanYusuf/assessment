'use client';

import { useState, useRef, useEffect } from 'react';
import { MessageList } from '@/components/chat/MessageList';
import { ChatInput } from '@/components/chat/ChatInput';
import { RecommendationList } from '@/components/recommendations/RecommendationList';
import { Header } from '@/components/layout/Header';
import { ComparisonModal } from '@/components/comparison/ComparisonModal';
import { useChat } from '@/hooks/useChat';
import { Message, Recommendation } from '@/lib/types';

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: 'Hello! I\'m your SHL Assessment Recommender. I can help you find the right talent assessments for your hiring needs. What role or skills are you looking to assess?',
      timestamp: new Date(),
    },
  ]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [comparisonOpen, setComparisonOpen] = useState(false);
  const [selectedForComparison, setSelectedForComparison] = useState<Recommendation[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const { sendMessage } = useChat();
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  const handleSendMessage = async (content: string) => {
    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    
    try {
      const response = await sendMessage([...messages, userMessage]);
      
      // Add assistant message
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.reply,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, assistantMessage]);
      
      // Update recommendations
      if (response.recommendations && response.recommendations.length > 0) {
        setRecommendations(response.recommendations);
      }
      
      // End conversation if flagged
      if (response.end_of_conversation) {
        // Optionally disable input
      }
    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };
  
  const handleCompare = (recs: Recommendation[]) => {
    setSelectedForComparison(recs);
    setComparisonOpen(true);
  };
  
  return (
    <div className="flex flex-col h-screen bg-background">
      <Header />
      
      <div className="flex-1 flex overflow-hidden">
        {/* Main chat area */}
        <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full">
          <div className="flex-1 overflow-y-auto px-4 py-6">
            <MessageList messages={messages} isLoading={isLoading} />
            <div ref={messagesEndRef} />
          </div>
          
          <div className="border-t p-4">
            <ChatInput onSend={handleSendMessage} disabled={isLoading} />
          </div>
        </div>
        
        {/* Sidebar with recommendations */}
        {recommendations.length > 0 && (
          <div className="w-96 border-l bg-muted/30 p-4 overflow-y-auto">
            <RecommendationList 
              recommendations={recommendations}
              onCompare={handleCompare}
            />
          </div>
        )}
      </div>
      
      <ComparisonModal
        open={comparisonOpen}
        onOpenChange={setComparisonOpen}
        recommendations={selectedForComparison}
      />
    </div>
  );
}