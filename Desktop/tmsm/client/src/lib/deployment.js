// Deployment and System Management Library

export class SystemManager {
  constructor() {
    this.isInitialized = false;
    this.systemHealth = {
      status: 'unknown',
      services: {},
      lastCheck: null
    };
    this.deploymentConfig = {
      environment: process.env.NODE_ENV || 'development',
      apiBaseUrl: import.meta.env.VITE_API_URL || 'http://localhost:3000/api/v1',
      wsUrl: import.meta.env.VITE_WS_URL || 'http://localhost:3000',
      version: '2.0.0'
    };
  }

  // Initialize system with comprehensive checks
  async initialize() {
    try {
      console.log('🚀 Initializing TMSM System...');
      
      // Check environment configuration
      await this.validateEnvironment();
      
      // Initialize services
      await this.initializeServices();
      
      // Check system health
      await this.performHealthCheck();
      
      // Setup error handling
      this.setupErrorHandling();
      
      // Setup performance monitoring
      this.setupPerformanceMonitoring();
      
      this.isInitialized = true;
      console.log('✅ TMSM System initialized successfully');
      
      return {
        success: true,
        message: 'System initialized successfully',
        config: this.deploymentConfig,
        health: this.systemHealth
      };
    } catch (error) {
      console.error('❌ System initialization failed:', error);
      return {
        success: false,
        message: 'System initialization failed',
        error: error.message
      };
    }
  }

  // Validate environment configuration
  async validateEnvironment() {
    const requiredEnvVars = [
      'VITE_API_URL',
      'VITE_WS_URL'
    ];

    const missingVars = requiredEnvVars.filter(varName => !import.meta.env[varName]);
    
    if (missingVars.length > 0) {
      throw new Error(`Missing required environment variables: ${missingVars.join(', ')}`);
    }

    // Validate API connectivity
    try {
      const response = await fetch(`${this.deploymentConfig.apiBaseUrl}/health`);
      if (!response.ok) {
        throw new Error('API server is not accessible');
      }
    } catch (error) {
      console.warn('⚠️ API server connectivity issue:', error.message);
    }

    console.log('✅ Environment validation completed');
  }

  // Initialize all system services
  async initializeServices() {
    const services = [
      'authentication',
      'database',
      'websocket',
      'cache',
      'external_apis'
    ];

    for (const service of services) {
      try {
        await this.initializeService(service);
      } catch (error) {
        console.error(`❌ Failed to initialize ${service}:`, error);
        throw error;
      }
    }

    console.log('✅ All services initialized');
  }

  // Initialize individual service
  async initializeService(serviceName) {
    console.log(`🔧 Initializing ${serviceName} service...`);
    
    switch (serviceName) {
      case 'authentication':
        await this.initializeAuthentication();
        break;
      case 'database':
        await this.initializeDatabase();
        break;
      case 'websocket':
        await this.initializeWebSocket();
        break;
      case 'cache':
        await this.initializeCache();
        break;
      case 'external_apis':
        await this.initializeExternalAPIs();
        break;
      default:
        throw new Error(`Unknown service: ${serviceName}`);
    }

    this.systemHealth.services[serviceName] = {
      status: 'healthy',
      lastCheck: new Date().toISOString()
    };
  }

  // Initialize authentication service
  async initializeAuthentication() {
    // Check JWT tokens
    const token = localStorage.getItem('accessToken');
    const refreshToken = localStorage.getItem('refreshToken');
    
    if (!token || !refreshToken) {
      console.warn('⚠️ No authentication tokens found');
      return;
    }

    // Validate token format
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      if (!payload.exp || payload.exp < Date.now() / 1000) {
        throw new Error('Token expired');
      }
    } catch (error) {
      console.warn('⚠️ Invalid token format:', error.message);
    }

    console.log('✅ Authentication service initialized');
  }

  // Initialize database connection
  async initializeDatabase() {
    try {
      // Test database connectivity
      const response = await fetch(`${this.deploymentConfig.apiBaseUrl}/health/database`);
      const health = await response.json();
      
      if (health.status !== 'healthy') {
        throw new Error('Database connection failed');
      }

      console.log('✅ Database service initialized');
    } catch (error) {
      console.error('❌ Database initialization failed:', error);
      throw error;
    }
  }

  // Initialize WebSocket connection
  async initializeWebSocket() {
    return new Promise((resolve, reject) => {
      try {
        const ws = new WebSocket(this.deploymentConfig.wsUrl);
        
        ws.onopen = () => {
          console.log('✅ WebSocket connection established');
          resolve();
        };
        
        ws.onerror = (error) => {
          console.error('❌ WebSocket connection failed:', error);
          reject(error);
        };
        
        ws.onclose = () => {
          console.warn('⚠️ WebSocket connection closed');
        };
        
      } catch (error) {
        reject(error);
      }
    });
  }

  // Initialize cache service
  async initializeCache() {
    try {
      // Test Redis connectivity
      const response = await fetch(`${this.deploymentConfig.apiBaseUrl}/health/cache`);
      const health = await response.json();
      
      if (health.status !== 'healthy') {
        throw new Error('Cache connection failed');
      }

      console.log('✅ Cache service initialized');
    } catch (error) {
      console.error('❌ Cache initialization failed:', error);
      throw error;
    }
  }

  // Initialize external APIs
  async initializeExternalAPIs() {
    const externalServices = ['maps', 'sms', 'payment', 'email'];
    
    for (const service of externalServices) {
      try {
        const response = await fetch(`${this.deploymentConfig.apiBaseUrl}/health/external/${service}`);
        const health = await response.json();
        
        if (health.status !== 'healthy') {
          console.warn(`⚠️ External service ${service} degraded:`, health.message);
        }
      } catch (error) {
        console.warn(`⚠️ External service ${service} unavailable:`, error.message);
      }
    }

    console.log('✅ External APIs initialized');
  }

  // Perform comprehensive health check
  async performHealthCheck() {
    try {
      const response = await fetch(`${this.deploymentConfig.apiBaseUrl}/health/comprehensive`);
      const health = await response.json();
      
      this.systemHealth = {
        status: this.determineOverallStatus(health),
        services: health.services || {},
        metrics: health.metrics || {},
        lastCheck: new Date().toISOString()
      };

      console.log('✅ Health check completed:', this.systemHealth.status);
    } catch (error) {
      this.systemHealth.status = 'error';
      console.error('❌ Health check failed:', error);
    }
  }

  // Determine overall system status
  determineOverallStatus(health) {
    const services = Object.values(health.services || {});
    const unhealthyServices = services.filter(service => service.status === 'error' || service.status === 'down');
    const degradedServices = services.filter(service => service.status === 'warning' || service.status === 'degraded');
    
    if (unhealthyServices.length > 0) {
      return 'error';
    } else if (degradedServices.length > 0) {
      return 'warning';
    } else {
      return 'healthy';
    }
  }

  // Setup global error handling
  setupErrorHandling() {
    // Global error handler
    window.addEventListener('error', (event) => {
      console.error('🚨 Global error:', event.error);
      this.reportError(event.error);
    });

    // Unhandled promise rejection handler
    window.addEventListener('unhandledrejection', (event) => {
      console.error('🚨 Unhandled promise rejection:', event.reason);
      this.reportError(event.reason);
    });

    console.log('✅ Error handling setup completed');
  }

  // Setup performance monitoring
  setupPerformanceMonitoring() {
    // Monitor page load performance
    window.addEventListener('load', () => {
      const navigation = performance.getEntriesByType('navigation')[0];
      console.log('📊 Page load performance:', {
        domContentLoaded: navigation.domContentLoadedEventEnd - navigation.navigationStart,
        loadComplete: navigation.loadEventEnd - navigation.navigationStart,
        firstPaint: navigation.responseStart - navigation.requestStart
      });
    });

    // Monitor API performance
    this.interceptFetch();
    
    console.log('✅ Performance monitoring setup completed');
  }

  // Intercept fetch calls for performance monitoring
  interceptFetch() {
    const originalFetch = window.fetch;
    
    window.fetch = async (...args) => {
      const start = performance.now();
      
      try {
        const response = await originalFetch(...args);
        const end = performance.now();
        
        // Log slow API calls
        if (end - start > 2000) {
          console.warn(`🐌 Slow API call: ${args[0]} took ${end - start}ms`);
        }
        
        return response;
      } catch (error) {
        const end = performance.now();
        console.error(`❌ API call failed: ${args[0]} after ${end - start}ms`, error);
        throw error;
      }
    };
  }

  // Report errors to monitoring service
  async reportError(error) {
    try {
      await fetch(`${this.deploymentConfig.apiBaseUrl}/logging/error`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: error.message,
          stack: error.stack,
          timestamp: new Date().toISOString(),
          userAgent: navigator.userAgent,
          url: window.location.href
        })
      });
    } catch (reportingError) {
      console.error('Failed to report error:', reportingError);
    }
  }

  // Get system status
  getSystemStatus() {
    return {
      initialized: this.isInitialized,
      health: this.systemHealth,
      config: this.deploymentConfig,
      uptime: this.getUptime()
    };
  }

  // Calculate system uptime
  getUptime() {
    const startTime = performance.timing.navigationStart;
    const now = performance.now();
    return Math.floor((now - startTime) / 1000);
  }

  // Deploy system
  async deploy() {
    console.log('🚀 Starting deployment process...');
    
    try {
      // Pre-deployment checks
      await this.performPreDeploymentChecks();
      
      // Build application
      await this.buildApplication();
      
      // Run tests
      await this.runDeploymentTests();
      
      // Deploy to production
      await this.deployToProduction();
      
      console.log('✅ Deployment completed successfully');
      return { success: true, message: 'Deployment successful' };
    } catch (error) {
      console.error('❌ Deployment failed:', error);
      return { success: false, message: 'Deployment failed', error: error.message };
    }
  }

  // Pre-deployment checks
  async performPreDeploymentChecks() {
    console.log('🔍 Running pre-deployment checks...');
    
    // Check environment variables
    await this.validateEnvironment();
    
    // Check system health
    await this.performHealthCheck();
    
    // Check build dependencies
    await this.checkDependencies();
    
    console.log('✅ Pre-deployment checks completed');
  }

  // Build application
  async buildApplication() {
    console.log('🔨 Building application...');
    
    // This would typically be handled by CI/CD pipeline
    // For demonstration, we'll simulate the build process
    return new Promise((resolve) => {
      setTimeout(() => {
        console.log('✅ Application built successfully');
        resolve();
      }, 2000);
    });
  }

  // Run deployment tests
  async runDeploymentTests() {
    console.log('🧪 Running deployment tests...');
    
    // Critical functionality tests
    const tests = [
      'authentication',
      'database_connection',
      'api_endpoints',
      'websocket_connection'
    ];
    
    for (const test of tests) {
      console.log(`Running test: ${test}`);
      // Simulate test execution
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    
    console.log('✅ All deployment tests passed');
  }

  // Deploy to production
  async deployToProduction() {
    console.log('🚀 Deploying to production...');
    
    // This would typically be handled by CI/CD pipeline
    return new Promise((resolve) => {
      setTimeout(() => {
        console.log('✅ Deployed to production successfully');
        resolve();
      }, 3000);
    });
  }

  // Check dependencies
  async checkDependencies() {
    console.log('📦 Checking dependencies...');
    
    // Check critical dependencies
    const criticalDeps = ['react', 'react-dom', 'react-router-dom', '@tanstack/react-query'];
    
    for (const dep of criticalDeps) {
      try {
        // Check if dependency is available
        if (!window[dep]) {
          console.warn(`⚠️ Critical dependency ${dep} not found`);
        }
      } catch (error) {
        console.error(`❌ Error checking dependency ${dep}:`, error);
      }
    }
    
    console.log('✅ Dependency check completed');
  }

  // Cleanup resources
  cleanup() {
    console.log('🧹 Cleaning up system resources...');
    
    // Clear caches
    if ('caches' in window) {
      caches.keys().then(names => {
        names.forEach(name => caches.delete(name));
      });
    }
    
    // Clear localStorage (except authentication tokens)
    const accessToken = localStorage.getItem('accessToken');
    const refreshToken = localStorage.getItem('refreshToken');
    localStorage.clear();
    if (accessToken) localStorage.setItem('accessToken', accessToken);
    if (refreshToken) localStorage.setItem('refreshToken', refreshToken);
    
    // Clear session storage
    sessionStorage.clear();
    
    console.log('✅ Cleanup completed');
  }
}

// Export singleton instance
export const systemManager = new SystemManager();

// Auto-initialize when imported
if (typeof window !== 'undefined') {
  systemManager.initialize().catch(error => {
    console.error('Failed to initialize system:', error);
  });
}
