import React from 'react';

interface ConfidenceBadgeProps {
  confidence: number;
}

const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({ confidence }) => {
  let color = 'bg-red-500';
  let bgColor = 'bg-red-50';
  let textColor = 'text-red-700';
  let borderColor = 'border-red-200';

  if (confidence >= 0.9) {
    color = 'bg-green-500';
    bgColor = 'bg-green-50';
    textColor = 'text-green-700';
    borderColor = 'border-green-200';
  } else if (confidence >= 0.7) {
    color = 'bg-amber-500';
    bgColor = 'bg-amber-50';
    textColor = 'text-amber-700';
    borderColor = 'border-amber-200';
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium ${bgColor} ${textColor} border ${borderColor}`}>
      <span className={`w-2 h-2 rounded-full ${color}`}></span>
      Rule match score: {(confidence * 100).toFixed(1)}%
    </span>
  );
};

export default ConfidenceBadge;
