import React, { useState, useMemo } from 'react';
import { CopyIcon, CheckIcon, ReactIcon } from './Icons';

interface CodeViewerProps {
  code: string;
}

const FolderIcon = () => (
    <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4 mr-2 text-sky-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
    </svg>
);

export const CodeViewer: React.FC<CodeViewerProps> = ({ code }) => {
  const [copied, setCopied] = useState(false);

  const componentName = useMemo(() => {
    const match = code.match(/export\s+default\s+function\s+([A-Z][a-zA-Z0-9_]*)/);
    return match ? `${match[1]}.tsx` : 'Component.tsx';
  }, [code]);

  const handleCopy = () => {
    navigator.clipboard.writeText(code).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  return (
    <div className="h-full bg-[#1e1e1e] font-mono text-sm flex flex-col">
      <div className="flex-shrink-0 p-3 bg-[#333333] text-gray-300 text-xs border-b border-black/30">
          <div className="flex items-center">
              <FolderIcon />
              <span>src / components /</span>
              <ReactIcon className="w-4 h-4 mx-2 text-cyan-400" />
              <span className="font-bold text-white">{componentName}</span>
          </div>
      </div>
      <div className="relative flex-grow">
        <button
          onClick={handleCopy}
          className="absolute top-3 right-3 p-2 bg-gray-700/50 rounded-lg text-gray-300 hover:bg-gray-600/50 transition-colors duration-200 z-10"
          aria-label="Copy code"
        >
          {copied ? (
            <CheckIcon className="w-5 h-5 text-green-400" />
          ) : (
            <CopyIcon className="w-5 h-5" />
          )}
        </button>
        <div className="h-full overflow-auto p-4">
          <pre><code className="language-tsx">{code}</code></pre>
        </div>
      </div>
    </div>
  );
};