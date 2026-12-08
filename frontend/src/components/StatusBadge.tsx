import React from 'react';
import { CheckCircle2, Clock, XCircle, Edit3 } from 'lucide-react';

interface StatusBadgeProps {
  status: string;
}

const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const normalizedStatus = status?.toLowerCase() || 'pending';
  
  if (normalizedStatus === 'verified') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800 border border-green-200">
        <CheckCircle2 className="w-3 h-3" />
        Verified
      </span>
    );
  }
  
  if (normalizedStatus === 'rejected') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800 border border-red-200">
        <XCircle className="w-3 h-3" />
        Rejected
      </span>
    );
  }

  if (normalizedStatus === 'modified') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800 border border-blue-200">
        <Edit3 className="w-3 h-3" />
        Modified
      </span>
    );
  }

  // Pending
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-100 text-amber-800 border border-amber-200">
      <Clock className="w-3 h-3" />
      Pending
    </span>
  );
};

export default StatusBadge;
