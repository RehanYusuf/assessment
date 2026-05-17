'use client';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ExternalLink, Plus } from 'lucide-react';
import { Recommendation } from '@/lib/types';

interface RecommendationCardProps {
  recommendation: Recommendation;
  onAddToComparison?: () => void;
  isSelected?: boolean;
}

const testTypeLabels: Record<string, string> = {
  'A': 'Ability & Aptitude',
  'B': 'Biodata & Situational',
  'C': 'Competencies',
  'D': 'Development & 360',
  'E': 'Assessment Exercises',
  'K': 'Knowledge & Skills',
  'P': 'Personality & Behavior',
  'S': 'Simulations',
};

export function RecommendationCard({ 
  recommendation, 
  onAddToComparison,
  isSelected 
}: RecommendationCardProps) {
  return (
    <Card className={`transition-all ${isSelected ? 'ring-2 ring-primary' : ''}`}>
      <CardHeader className="pb-2">
        <div className="flex justify-between items-start">
          <CardTitle className="text-base font-medium">
            {recommendation.name}
          </CardTitle>
          <Badge variant="outline">
            {testTypeLabels[recommendation.test_type] || recommendation.test_type}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        <div className="flex justify-between items-center mt-2">
          <Button variant="ghost" size="sm" asChild>
            <a href={recommendation.url} target="_blank" rel="noopener noreferrer">
              <ExternalLink className="h-3 w-3 mr-1" />
              View
            </a>
          </Button>
          
          {onAddToComparison && (
            <Button 
              variant={isSelected ? "secondary" : "outline"} 
              size="sm"
              onClick={onAddToComparison}
            >
              <Plus className="h-3 w-3 mr-1" />
              {isSelected ? 'Selected' : 'Compare'}
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}