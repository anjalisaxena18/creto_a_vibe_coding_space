
import React from 'react';
import { MagicWandIcon } from './Icons';

export const Header: React.FC = () => {
  return (
    <header className="flex items-center justify-between p-4 border-b border-gray-700/50 bg-gray-900/70 backdrop-blur-sm sticky top-0 z-20 h-[80px]">
      <div className="flex items-center space-x-3">
        <div className="p-2 bg-purple-600/20 rounded-lg">
          <MagicWandIcon className="w-8 h-8 text-purple-400" />
        </div>
        <h1 className="text-2xl font-bold tracking-tighter text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-500">
          Zyno-Genie
        </h1>
      </div>
      <div className="text-sm text-gray-400">
        AI-Powered React Code Generation
      </div>
    </header>
  );
};
