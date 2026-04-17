"""
Presigned URL Fetcher - Utility for fetching data from presigned URLs
Handles async HTTP requests with proper error handling and logging
Supports both text and binary data (PDF, images, etc.)
"""

import base64
import logging
from typing import Optional, Tuple
from urllib.parse import urlparse, unquote

import httpx

logger = logging.getLogger(__name__)


class PresignedURLFetcher:
    """
    Utility class for fetching data from presigned URLs.
    
    Provides async HTTP GET with:
    - URL validation
    - Timeout handling
    - Error handling for various HTTP failures
    - Structured logging
    - Support for binary data (PDF, images, etc.)
    - Content-type detection
    - Filename extraction
    """
    
    def __init__(self, timeout: int = 300):
        """
        Initialize the fetcher.
        
        Args:
            timeout: Request timeout in seconds (default: 30)
        """
        self.timeout = timeout
        
    def _validate_url(self, url: str) -> bool:
        """
        Validate URL format.
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is valid, False otherwise
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def _extract_filename_from_url(self, url: str) -> str:
        """
        Extract filename from URL path.
        
        Args:
            url: URL to extract filename from
            
        Returns:
            Extracted filename or default
        """
        try:
            parsed = urlparse(url)
            path_parts = parsed.path.split('/')
            filename = unquote(path_parts[-1]) if path_parts else "downloaded_file"
            # Remove query parameters if present
            filename = filename.split('?')[0]
            return filename if filename else "downloaded_file"
        except Exception:
            return "downloaded_file"
    
    def _extract_filename_from_headers(self, response: httpx.Response) -> Optional[str]:
        """
        Extract filename from Content-Disposition header.
        
        Args:
            response: HTTP response object
            
        Returns:
            Extracted filename or None
        """
        try:
            content_disposition = response.headers.get('content-disposition', '')
            if 'filename=' in content_disposition:
                # Extract filename from: attachment; filename="file.pdf"
                parts = content_disposition.split('filename=')
                if len(parts) > 1:
                    filename = parts[1].strip().strip('"').strip("'")
                    return unquote(filename) if filename else None
        except Exception:
            pass
        return None
    
    async def fetch(self, url: str) -> Optional[Tuple[bytes, str, str]]:
        """
        Fetch data from a presigned URL.
        
        Supports both text and binary data (PDF, images, etc.).
        Extracts content-type and filename from response.
        
        Args:
            url: Presigned URL to fetch from
            
        Returns:
            Tuple of (content_bytes, content_type, filename) if successful, None if failed
            
        Raises:
            No exceptions - all errors are caught and logged
        """
        if not url:
            logger.warning("Presigned URL is empty, skipping fetch")
            return None
            
        if not self._validate_url(url):
            logger.error(f"Invalid presigned URL format: {url[:100]}")
            return None
        
        logger.info(f"Fetching data from presigned URL (FULL): {url}")
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                
                logger.info(
                    f"[PresignedURLFetcher] HTTP response: status={response.status_code}, "
                    f"headers={dict(response.headers)}"
                )
                
                # Check response status
                if response.status_code != 200:
                    logger.error(
                        f"Presigned URL fetch failed with status {response.status_code}: {url}"
                    )
                    return None
                
                # Get binary content (works for both text and binary files)
                content = response.content
                
                if not content:
                    logger.warning(f"Presigned URL returned empty content: {url}")
                    return None
                
                # Log raw byte data preview
                logger.info(
                    f"[PresignedURLFetcher] Raw bytes received: {len(content)} bytes, "
                    f"first 200 bytes (repr): {repr(content[:200])}"
                )
                
                # Convert to base64 and log preview
                b64_preview = base64.b64encode(content).decode("utf-8")
                logger.info(
                    f"[PresignedURLFetcher] Base64 encoded: {len(b64_preview)} chars, "
                    f"preview (first 200 chars): {b64_preview[:200]}..."
                )
                
                # Extract content type from response headers
                content_type = response.headers.get('content-type', 'application/octet-stream')
                
                # Extract filename (try Content-Disposition first, then URL)
                filename = self._extract_filename_from_headers(response)
                if not filename:
                    filename = self._extract_filename_from_url(url)
                
                logger.info(
                    f"[PresignedURLFetcher] SUCCESS: {len(content)} bytes, "
                    f"content_type={content_type}, filename={filename}"
                )
                
                return (content, content_type, filename)
                
        except httpx.TimeoutException:
            logger.error(
                f"Presigned URL fetch timed out after {self.timeout}s: {url}"
            )
            return None
            
        except httpx.HTTPError as e:
            logger.error(
                f"HTTP error fetching presigned URL: {e.__class__.__name__}: {str(e)[:500]}, URL: {url}"
            )
            return None
            
        except Exception as e:
            logger.error(
                f"Unexpected error fetching presigned URL: {e.__class__.__name__}: {str(e)[:200]}",
                exc_info=True
            )
            return None
