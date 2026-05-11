
import time
import functools
from agent.logger import log_step


def retry_api_call(max_retries: int = 5, base_delay: float = 2.0):
    """
    Decorator that retries a function on API rate-limit (429) or transient errors.
    Uses exponential backoff: base_delay * 2^attempt (2s, 4s, 8s, 16s, 32s).
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    error_str = str(e)

                    is_rate_limit = "429" in error_str or "rate limit" in error_str.lower()
                    is_server_error = any(code in error_str for code in ["500", "502", "503", "504"])

                    if is_rate_limit or is_server_error:
                        delay = base_delay * (2 ** attempt)
                        log_step(
                            "swarm",
                            f"Rate limited (attempt {attempt + 1}/{max_retries}). "
                            f"Backing off {delay:.0f}s..."
                        )
                        time.sleep(delay)
                    else:
                        raise
            raise last_exception
        return wrapper
    return decorator
