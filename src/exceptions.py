"""
src/exceptions.py - Unified exception hierarchy for QtoolSearch.

Provides consistent error handling across all entry points (app.py, api.py, scripts).
"""
from typing import Any, Dict, Optional


class QtoolSearchError(Exception):
    """Base exception for all QtoolSearch errors."""
    
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": self.message,
            "code": self.code,
            "details": self.details,
        }


class ValidationError(QtoolSearchError):
    """Raised when input validation fails."""
    
    def __init__(self, message: str, field: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR", details)
        self.field = field


class NotFoundError(QtoolSearchError):
    """Raised when a requested resource is not found."""
    
    def __init__(self, message: str, resource_type: Optional[str] = None, resource_id: Optional[str] = None):
        details = {}
        if resource_type:
            details["resource_type"] = resource_type
        if resource_id:
            details["resource_id"] = resource_id
        super().__init__(message, "NOT_FOUND", details)


class CatalogError(QtoolSearchError):
    """Raised when catalog operations fail."""
    
    def __init__(self, message: str, operation: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CATALOG_ERROR", details)
        self.operation = operation


class SyncError(QtoolSearchError):
    """Raised when catalog synchronization fails."""
    
    def __init__(self, message: str, source: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "SYNC_ERROR", details)
        self.source = source


class LLMAPIError(QtoolSearchError):
    """Raised when LLM API calls fail."""
    
    def __init__(self, message: str, provider: Optional[str] = None, model: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "LLM_API_ERROR", details)
        self.provider = provider
        self.model = model


class RateLimitError(QtoolSearchError):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded", retry_after: Optional[int] = None):
        details = {}
        if retry_after:
            details["retry_after_seconds"] = retry_after
        super().__init__(message, "RATE_LIMIT", details)


class AuthenticationError(QtoolSearchError):
    """Raised when authentication fails."""
    
    def __init__(self, message: str = "Authentication required"):
        super().__init__(message, "AUTH_ERROR")


class ConfigurationError(QtoolSearchError):
    """Raised when configuration is invalid or missing."""
    
    def __init__(self, message: str, config_key: Optional[str] = None):
        details = {}
        if config_key:
            details["config_key"] = config_key
        super().__init__(message, "CONFIG_ERROR", details)


# Helper functions for consistent error responses

def format_error_response(error: Exception, include_traceback: bool = False) -> Dict[str, Any]:
    """Format an exception into a standardized error response dict."""
    if isinstance(error, QtoolSearchError):
        response = error.to_dict()
    else:
        response = {
            "error": str(error),
            "code": "INTERNAL_ERROR",
            "details": {},
        }
    
    if include_traceback:
        import traceback
        response["traceback"] = traceback.format_exc()
    
    return response


def handle_errors(log_errors: bool = True):
    """Decorator for consistent error handling in API endpoints."""
    def decorator(func):
        import functools
        import logging
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except QtoolSearchError:
                raise  # Re-raise our custom exceptions
            except ValueError as e:
                raise ValidationError(str(e))
            except KeyError as e:
                raise ValidationError(f"Missing required field: {e}")
            except FileNotFoundError as e:
                raise NotFoundError(str(e))
            except PermissionError as e:
                raise AuthenticationError(str(e))
            except Exception as e:
                if log_errors:
                    logging.exception(f"Unexpected error in {func.__name__}")
                raise QtoolSearchError(f"Internal error: {e}")
        
        return wrapper
    return decorator
