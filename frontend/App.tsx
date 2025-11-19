import React, { useState, useCallback, useEffect } from 'react';
import { PromptControls } from './components/PromptControls';
import { CodePreview } from './components/CodePreview';
import { CodeViewer } from './components/CodeViewer';
import { Header } from './components/Header';
import { MagicWandIcon, CodeIcon, EyeIcon, ExpandIcon, CollapseIcon, SaveIcon, HistoryIcon, SparklesIcon, ExternalLinkIcon } from './components/Icons';
import { HistoryPanel } from './components/HistoryPanel';

type Tab = 'preview' | 'code';
type LeftTab = 'create' | 'history';

export interface HistoryItem {
  id: string;
  prompt: string;
  code: string;
  createdAt: string;
}

const generatePreviewHtml = (componentCode: string) => {
  const processedCode = componentCode.replace(/import\s+React(,\s*\{([^}]+)\})?\s+from\s+['"]react['"];?/g, (match, withHooks, hooks) => {
    if (hooks) {
      return `const { ${hooks.trim()} } = React;`;
    }
    return '';
  });

  const componentName = componentCode.match(/export\s+default\s+function\s+([A-Z][a-zA-Z0-9_]*)/)?.[1] || 'Component';

  return `
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>Component Preview: ${componentName}</title>
      <script src="https://cdn.tailwindcss.com"></script>
      <script src="https://unpkg.com/react@18/umd/react.development.js"></script>
      <script src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
      <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    </head>
    <body class="bg-gray-100 dark:bg-gray-900 flex items-center justify-center min-h-screen p-4">
      <div id="root" class="w-full h-full flex items-center justify-center"></div>
      <script type="text/babel">
        try {
          ${processedCode}

          const container = document.getElementById('root');
          const root = ReactDOM.createRoot(container);
          root.render(React.createElement(${componentName}));
        } catch (e) {
          const root = document.getElementById('root');
          root.innerHTML = '<div style="color: red; font-family: monospace; padding: 2rem;"><h3>Preview Error:</h3><pre>' + e.message + '</pre></div>';
          console.error(e);
        }
      </script>
    </body>
    </html>
  `;
};

export default function App() {
  const [prompt, setPrompt] = useState<string>('');
  const [generatedCode, setGeneratedCode] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>('preview');
  const [activeLeftTab, setActiveLeftTab] = useState<LeftTab>('create');
  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [currentHistoryId, setCurrentHistoryId] = useState<string | null>(null);

  useEffect(() => {
    try {
      const storedHistory = localStorage.getItem('creto-history');
      if (storedHistory) {
        setHistory(JSON.parse(storedHistory));
      }
    } catch (e) {
      console.error("Failed to load history from localStorage", e);
    }
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem('creto-history', JSON.stringify(history));
    } catch (e) {
      console.error("Failed to save history to localStorage", e);
    }
  }, [history]);

  const handleGenerate = useCallback(async (newPrompt: string) => {
    if (!newPrompt) {
      setError('Please enter a description for the component you want to create.');
      return;
    }
    setIsLoading(true);
    setError(null);
    setGeneratedCode('');
    setCurrentHistoryId(null);
    setPrompt(newPrompt);

    try {
      const response = await fetch('http://localhost:8070/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          accept: 'application/json',
        },
        body: JSON.stringify({ prompt: newPrompt }),
      });

      if (!response.ok) {
        throw new Error(`API Error: ${response.statusText}`);
      }

      const data = await response.json();

      if (!data.code) {
        throw new Error('Invalid API response: "code" field not found');
      }

      setGeneratedCode(data.code);
      setActiveTab('preview');
    } catch (err: any) {
      setError(err.message || 'An unknown error occurred.');
      setGeneratedCode('');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleSave = () => {
    if (!generatedCode || currentHistoryId) return;

    const newId = crypto.randomUUID();
    const newItem: HistoryItem = {
      id: newId,
      prompt: prompt,
      code: generatedCode,
      createdAt: new Date().toISOString(),
    };
    setHistory(prev => [newItem, ...prev]);
    setCurrentHistoryId(newId);
  };

  const handleLoad = (item: HistoryItem) => {
    setPrompt(item.prompt);
    setGeneratedCode(item.code);
    setCurrentHistoryId(item.id);
    setError(null);
    setActiveLeftTab('create');
    setActiveTab('preview');
  };

  const handleDelete = (id: string) => {
    setHistory(prev => prev.filter(item => item.id !== id));
  };

  const handleOpenInNewTab = () => {
    if (!generatedCode) return;
    const htmlContent = generatePreviewHtml(generatedCode);
    const blob = new Blob([htmlContent], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    window.open(url, '_blank');
    URL.revokeObjectURL(url);
  };

  const welcomeContent = (
    <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 p-8">
      <MagicWandIcon className="w-24 h-24 mb-6 text-purple-500 opacity-30" />
      <h2 className="text-2xl font-bold text-gray-300">Welcome to creto</h2>
      <p className="mt-2 max-w-md">
        Describe the React component you want to build, and watch the magic happen. Your generated component will appear here.
      </p>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 to-black text-white flex flex-col font-sans">
      <Header />
      <main className={`flex-grow grid grid-cols-1 ${isExpanded ? '' : 'lg:grid-cols-2'} gap-4 p-4 lg:p-6 h-[calc(100vh-80px)]`}>
        {/* Left Panel: Controls */}
        <div className={`flex-col bg-gray-900/50 border border-gray-700/50 rounded-lg shadow-2xl overflow-hidden ${isExpanded ? 'hidden' : 'flex'}`}>
          <div className="flex border-b border-gray-700/50 bg-gray-800/40 p-2">
            <TabButton
              label="Create"
              icon={<SparklesIcon className="w-5 h-5" />}
              isActive={activeLeftTab === 'create'}
              onClick={() => setActiveLeftTab('create')}
            />
            <TabButton
              label="History"
              icon={<HistoryIcon className="w-5 h-5" />}
              // isActive={activeLeftId === 'history'}
              onClick={() => setActiveLeftTab('history')}
            />
          </div>
          <div className="flex-grow overflow-y-auto">
            {activeLeftTab === 'create' && (
              <PromptControls
                prompt={prompt}
                setPrompt={setPrompt}
                onGenerate={handleGenerate}
                isLoading={isLoading}
              />
            )}
            {activeLeftTab === 'history' && (
              <HistoryPanel
                history={history}
                onLoad={handleLoad}
                onDelete={handleDelete}
              />
            )}
          </div>
        </div>

        {/* Right Panel: Output */}
        <div className={`flex flex-col bg-gray-900/50 border border-gray-700/50 rounded-lg shadow-2xl overflow-hidden ${isExpanded ? 'lg:col-span-2' : ''}`}>
          <div className="flex items-center justify-between border-b border-gray-700/50 p-2 bg-gray-800/40">
            <div className="flex items-center space-x-1">
              {generatedCode && activeTab === 'preview' && (
                <button
                  onClick={handleOpenInNewTab}
                  className="p-2 text-gray-400 hover:text-white hover:bg-gray-700/50 rounded-md transition-colors"
                  aria-label="Open preview in new tab"
                  title="Open preview in new tab"
                >
                  <ExternalLinkIcon className="w-5 h-5" />
                </button>
              )}
              <TabButton
                label="Preview"
                icon={<EyeIcon className="w-5 h-5" />}
                isActive={activeTab === 'preview'}
                onClick={() => setActiveTab('preview')}
              />
              <TabButton
                label="Code"
                icon={<CodeIcon className="w-5 h-5" />}
                isActive={activeTab === 'code'}
                onClick={() => setActiveTab('code')}
              />
            </div>
            <div className="flex items-center space-x-2">
              {error && <div className="text-red-400 text-sm px-4 truncate animate-pulse">Error generating component</div>}
              <button
                onClick={handleSave}
                disabled={!generatedCode || !!currentHistoryId}
                className="flex items-center space-x-2 px-3 py-2 text-sm font-medium rounded-md transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-purple-500 bg-gray-700/50 text-gray-300 hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
                aria-label="Save component"
              >
                <SaveIcon className="w-5 h-5" />
                <span>{currentHistoryId ? 'Saved' : 'Save'}</span>
              </button>
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="p-2 text-gray-400 hover:text-white hover:bg-gray-700/50 rounded-md transition-colors"
                aria-label={isExpanded ? 'Collapse panel' : 'Expand panel'}
              >
                {isExpanded ? <CollapseIcon className="w-5 h-5" /> : <ExpandIcon className="w-5 h-5" />}
              </button>
            </div>
          </div>
          <div className="flex-grow relative bg-black/20 overflow-y-auto">
            {isLoading && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-gray-900 bg-opacity-80 z-10">
                <MagicWandIcon className="w-16 h-16 text-purple-400 animate-pulse" />
                <p className="mt-4 text-lg">Generating your component...</p>
              </div>
            )}

            {error && !isLoading && (
              <div className="p-4 text-red-300 bg-red-900/30 h-full overflow-auto">
                <h3 className="font-bold mb-2">An Error Occurred:</h3>
                <pre className="text-sm whitespace-pre-wrap font-mono">{error}</pre>
              </div>
            )}

            {!isLoading && !error && !generatedCode && welcomeContent}

            <div className={`w-full h-full ${activeTab === 'preview' ? 'block' : 'hidden'}`}>
              {generatedCode && <CodePreview code={generatedCode} />}
            </div>
            <div className={`w-full h-full ${activeTab === 'code' ? 'block' : 'hidden'}`}>
              {generatedCode && <CodeViewer code={generatedCode} />}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

interface TabButtonProps {
  label: string;
  icon: React.ReactNode;
  isActive: boolean;
  onClick: () => void;
}

const TabButton: React.FC<TabButtonProps> = ({ label, icon, isActive, onClick }) => (
  <button
    onClick={onClick}
    className={`flex items-center space-x-2 px-4 py-2 text-sm font-medium rounded-md transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-purple-500 ${
      isActive
        ? 'bg-purple-600/30 text-purple-300'
        : 'text-gray-400 hover:bg-gray-700/50 hover:text-white'
    }`}
  >
    {icon}
    <span>{label}</span>
  </button>
);
