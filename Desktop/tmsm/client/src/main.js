import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'react-hot-toast';
import App from './App';
import './index.css';
import 'leaflet/dist/leaflet.css';

// Import system manager for initialization
import { systemManager } from './lib/deployment';

// Configure React Query with optimized settings
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60, // 1 minute
      retry: (failureCount, error) => {
        // Don't retry on 4xx errors
        if (error.status >= 400 && error.status < 500) {
          return false;
        }
        return failureCount < 3;
      },
      refetchOnWindowFocus: false, // Prevent unnecessary refetches
      refetchOnReconnect: true,
    },
    mutations: {
      retry: 1,
    },
  },
});

// Performance monitoring setup
const setupPerformanceMonitoring = () => {
  // Monitor React component performance
  if (process.env.NODE_ENV === 'production') {
    // Report web vitals
    import('web-vitals').then(({ getCLS, getFID, getFCP, getLCP, getTTFB }) => {
      getCLS(console.log);
      getFID(console.log);
      getFCP(console.log);
      getLCP(console.log);
      getTTFB(console.log);
    });
  }

  // Setup error boundaries
  window.addEventListener('error', (event) => {
    console.error('Global error:', event.error);
    systemManager.reportError(event.error);
  });

  window.addEventListener('unhandledrejection', (event) => {
    console.error('Unhandled promise rejection:', event.reason);
    systemManager.reportError(event.reason);
  });
};

// Service Worker registration for PWA capabilities
const registerServiceWorker = async () => {
  if ('serviceWorker' in navigator && process.env.NODE_ENV === 'production') {
    try {
      const registration = await navigator.serviceWorker.register('/sw.js');
      console.log('Service Worker registered:', registration);
      
      // Handle updates
      registration.addEventListener('updatefound', () => {
        console.log('New service worker found');
      });
      
    } catch (error) {
      console.error('Service Worker registration failed:', error);
    }
  }
};

// Initialize application
const initializeApp = async () => {
  try {
    console.log('🚀 Initializing TMSM Application...');
    
    // Setup performance monitoring
    setupPerformanceMonitoring();
    
    // Register service worker
    await registerServiceWorker();
    
    // Initialize system manager
    const systemStatus = await systemManager.initialize();
    
    if (!systemStatus.success) {
      console.error('❌ System initialization failed:', systemStatus.message);
      // Render error state
      renderErrorState(systemStatus.message);
      return;
    }
    
    console.log('✅ Application initialized successfully');
    
    // Render the main application
    renderApp();
    
  } catch (error) {
    console.error('❌ Application initialization failed:', error);
    renderErrorState(error.message);
  }
};

// Error state rendering
const renderErrorState = (errorMessage) => {
  const ErrorFallback = () => (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      flexDirection: 'column',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      backgroundColor: '#f8fafc',
      padding: '2rem',
      textAlign: 'center'
    }}>
      <div style={{
        maxWidth: '500px',
        padding: '2rem',
        backgroundColor: 'white',
        borderRadius: '8px',
        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
        border: '1px solid #e2e8f0'
      }}>
        <h1 style={{
          color: '#dc2626',
          fontSize: '1.5rem',
          marginBottom: '1rem',
          fontWeight: 'bold'
        }}>
          🚨 Application Error
        </h1>
        <p style={{
          color: '#4b5563',
          marginBottom: '1.5rem',
          lineHeight: '1.5'
        }}>
          {errorMessage}
        </p>
        <div style={{
          display: 'flex',
          gap: '1rem',
          justifyContent: 'center'
        }}>
          <button
            onClick={() => window.location.reload()}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: '#3b82f6',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '0.875rem',
              fontWeight: '500'
            }}
          >
            🔄 Reload Application
          </button>
          <button
            onClick={() => {
              localStorage.clear();
              sessionStorage.clear();
              window.location.reload();
            }}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: '#6b7280',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '0.875rem',
              fontWeight: '500'
            }}
          >
            🧹 Clear Cache & Reload
          </button>
        </div>
        <details style={{
          marginTop: '1.5rem',
          textAlign: 'left'
        }}>
          <summary style={{
            cursor: 'pointer',
            padding: '0.5rem',
            backgroundColor: '#f3f4f6',
            borderRadius: '4px',
            fontSize: '0.875rem'
          }}>
            📋 Technical Details
          </summary>
          <div style={{
            marginTop: '0.5rem',
            padding: '1rem',
            backgroundColor: '#f9fafb',
            borderRadius: '4px',
            fontSize: '0.75rem',
            fontFamily: 'monospace'
          }}>
            <div><strong>Error:</strong> {errorMessage}</div>
            <div><strong>Time:</strong> {new Date().toLocaleString()}</div>
            <div><strong>URL:</strong> {window.location.href}</div>
            <div><strong>User Agent:</strong> {navigator.userAgent}</div>
            <div><strong>System Health:</strong> {JSON.stringify(systemManager.getSystemStatus(), null, 2)}</div>
          </div>
        </details>
      </div>
    </div>
  );

  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <QueryClientProvider client={queryClient}>
        <ErrorFallback />
      </QueryClientProvider>
    </React.StrictMode>
  );
};

// Main application rendering
const renderApp = () => {
  const root = ReactDOM.createRoot(document.getElementById('root'));
  
  root.render(
    <React.StrictMode>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
          <Toaster
            position="top-right"
            toastOptions={{
              style: {
                fontFamily: 'Inter, sans-serif',
                fontSize: 14,
                borderRadius: 12,
                boxShadow: '0 4px 24px rgba(0,0,0,0.12)',
              },
              success: {
                style: { background: '#2D7D3A', color: '#fff' },
                duration: 4000,
              },
              error: {
                style: { background: '#B5251A', color: '#fff' },
                duration: 6000,
              },
              loading: {
                style: { background: '#1B4F8A', color: '#fff' },
                duration: 2000,
              },
            }}
          />
        </BrowserRouter>
      </QueryClientProvider>
    </React.StrictMode>
  );
};

// Start the application
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeApp);
} else {
  initializeApp();
}

// Export for external usage
export { queryClient, systemManager };
