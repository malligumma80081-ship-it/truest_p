import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.utils.logger import logger

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Capture request info
        method = request.method
        url = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        
        try:
            response = await call_next(request)
            process_time = (time.time() - start_time) * 1000
            
            # Log successful requests
            logger.info(
                f"API Request | {method} {url} | Status: {response.status_code} | "
                f"Time: {process_time:.2f}ms | IP: {client_ip}"
            )
            
            # Skip adding header for now as it causes hangs with BaseHTTPMiddleware
            # response.headers["X-Process-Time"] = str(process_time)
            return response
            
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logger.error(
                f"API Failure | {method} {url} | Error: {str(e)} | "
                f"Time: {process_time:.2f}ms | IP: {client_ip}"
            )
            # Re-raise so exception handlers can catch it
            raise e
