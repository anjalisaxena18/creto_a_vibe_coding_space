import React, { useEffect, useRef, useState } from 'react';
import ReactDOM from 'react-dom/client';
import { ExternalLinkIcon } from './Icons';

// Make React available to the dynamically executed code
(window as any).React = React;

interface CodePreviewProps {
  code: string;
}

const generatePreviewHtml = (componentCode: string) => {
    const componentName = componentCode.match(/export\s+default\s+function\s+([A-Z][a-zA-Z0-9_]*)/)?.[1] || 'Component';

    // Process the code to be runnable in a <script> tag
    const processedCode = componentCode
        // 1. Replace React imports with destructured constants from the global React object
        .replace(/import\s+React(,\s*\{([^}]+)\})?\s+from\s+['"]react['"];?/g, (match, withHooks, hooks) => {
            if (hooks) {
                return `const { ${hooks.trim()} } = React;`;
            }
            return '';
        })
        // 2. Remove 'export default' to make the function available in the script's scope
        .replace(/export\s+default\s+/, '');

    return `
      <!DOCTYPE html>
      <html lang="en">
      <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Component Preview: ${componentName}</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script src="https://unpkg.com/react@18.2.0/umd/react.development.js"></script>
        <script src="https://unpkg.com/react-dom@18.2.0/umd/react-dom.development.js"></script>
        <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
        <style>
            body { 
                background-color: #111827; /* bg-gray-900 */
            }
        </style>
      </head>
      <body class="flex items-center justify-center min-h-screen p-4">
        <div id="root" class="w-full h-full flex items-center justify-center"></div>
        <script type="text/babel">
          try {
            // The user's component code, processed to work in this environment
            ${processedCode}

            // --- Rendering Logic ---
            const container = document.getElementById('root');
            if (container) {
              const root = ReactDOM.createRoot(container);
              // Ensure the component exists before trying to render it
              if (typeof ${componentName} !== 'undefined' && typeof ${componentName} === 'function') {
                root.render(React.createElement(${componentName}));
              } else {
                throw new Error("Component '${componentName}' is not defined or is not a function. Check the generated code.");
              }
            } else {
               throw new Error("Root container not found.");
            }
          } catch (e) {
            // Display a friendly error overlay if something goes wrong
            document.body.innerHTML = '<div style="color: #fca5a5; padding: 2rem; font-family: monospace; background-color: #1e293b; height: 100vh; width: 100%; box-sizing: border-box; overflow: auto;">' +
              '<h2 style="font-size: 1.5rem; margin-bottom: 1rem; color: #ef4444;">Preview Error</h2><pre style="white-space: pre-wrap;">' + e.stack + '</pre>' +
            '</div>';
            console.error(e);
          }
        </script>
      </body>
      </html>
    `;
};


export const CodePreview: React.FC<CodePreviewProps> = ({ code }) => {
  const previewRef = useRef<HTMLDivElement>(null);
  const rootRef = useRef<ReactDOM.Root | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!code || !previewRef.current) return;

    const mountPoint = previewRef.current;

    // Unmount previous component if it exists
    if (rootRef.current) {
        rootRef.current.unmount();
        rootRef.current = null;
    }
    mountPoint.innerHTML = '';
    setError(null);

    // Use a timeout to allow the DOM to clear before rendering the new component
    const timer = setTimeout(() => {
        try {
            if (!mountPoint) return;
            
            const processedCode = code.replace(/import\s+React(,\s*\{([^}]+)\})?\s+from\s+['"]react['"];?/g, (match, withHooks, hooks) => {
              if (hooks) {
                  return `const { ${hooks.trim()} } = React;`;
              }
              return '';
            });

            const transformed = (window as any).Babel?.transform(processedCode, {
                presets: ['react', 'typescript'],
                filename: 'component.tsx',
            });

            if (!transformed || !transformed.code) {
                throw new Error("Babel transformation failed.");
            }

            const componentWrapper = `
                (function() {
                    let exports = {};
                    ${transformed.code.replace(/export\s+default\s+/, 'exports.default =')}
                    return exports.default;
                })();
            `;
            
            // eslint-disable-next-line no-eval
            const ComponentToRender = eval(componentWrapper);
            
            if (typeof ComponentToRender !== 'function') {
                console.error("Generated code did not evaluate to a function:", ComponentToRender);
                throw new Error('Generated code is not a valid React component.');
            }

            rootRef.current = ReactDOM.createRoot(mountPoint);
            rootRef.current.render(React.createElement(ComponentToRender));

        } catch (e: any) {
            console.error("Error rendering preview:", e);
            setError(`Preview Error: ${e.message}`);
        }
    }, 100); // Debounce to prevent rapid re-renders

    return () => {
        clearTimeout(timer);
        if (rootRef.current) {
            rootRef.current.unmount();
            rootRef.current = null;
        }
    };
  }, [code]);

  const openInNewTab = () => {
    try {
      const htmlContent = generatePreviewHtml(code);
      const blob = new Blob([htmlContent], { type: 'text/html' });
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
    } catch(e: any) {
      setError(`Failed to o pen in new tab: ${e.message}`);
      console.error("Error opening in new tab:", e);
    }
  };

  return (
    <div className="relative w-full h-full bg-black/30">
        <div 
            ref={previewRef}
            className="w-full min-h-full flex items-center justify-center p-4"
        />
        {error && (
            <div className="absolute inset-0 bg-red-900/80 text-red-200 p-4 font-mono text-sm overflow-auto z-10">
                <h3 className="font-bold mb-2">Could not render preview:</h3>
                <pre className="whitespace-pre-wrap">{error}</pre>
            </div>
        )}
        <button
            onClick={openInNewTab}
            className="absolute top-3 right-3 p-2 bg-gray-700/50 rounded-lg text-gray-300 hover:bg-gray-600/50 transition-colors duration-200 z-20"
            aria-label="Open preview in new tab"
            title="Open preview in new tab"
        >
            <ExternalLinkIcon className="w-5 h-5" />
        </button>
    </div>
  );
};