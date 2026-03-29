const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function (app) {
  // Proxy all API paths to FastAPI on port 8000.
  // selfHandleResponse: false is required so SSE (text/event-stream) responses
  // are piped straight through without buffering — buffering would break streaming audio.
  app.use(
    ['/books', '/characters', '/conversations', '/narrator', '/kokoro', '/portraits'],
    createProxyMiddleware({
      target: 'http://localhost:8000',
      changeOrigin: true,
      selfHandleResponse: false,
      on: {
        error: (err, req, res) => {
          console.error('[proxy] error:', err.message);
          if (!res.headersSent) {
            res.writeHead(502, { 'Content-Type': 'application/json' });
          }
          res.end(JSON.stringify({ detail: 'Proxy error: backend may be down.' }));
        },
      },
    })
  );
};
