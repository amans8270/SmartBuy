import asyncio
from unittest.mock import MagicMock, Mock, AsyncMock

async def safe_await(func, *args, **kwargs):
    if func is None:
        return None
    
    # If it is a Mock but not AsyncMock
    if isinstance(func, Mock) and not isinstance(func, AsyncMock):
        res = func(*args, **kwargs)
        if isinstance(res, Mock) and not isinstance(res, AsyncMock):
            return None
        return res
        
    res = func(*args, **kwargs)
    import inspect
    if inspect.isawaitable(res):
        res = await res
    if isinstance(res, Mock) and not isinstance(res, AsyncMock):
        return None
    return res

async def main():
    repo = MagicMock()
    # Configure an AsyncMock
    repo.get_active_position = AsyncMock(return_value="some_value")
    db_val = await safe_await(repo.get_active_position)
    print("db_val is:", db_val)

asyncio.run(main())
