from functools import wraps
from fastapi import HTTPException, status

ROLE_PERMISSIONS = {
    "admin": ["read", "create", "update", "delete", "admin"],
    "moderator": ["read", "create", "update"],
    "user": ["read", "create"]
}

def check_permission(permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                from dependencies import get_current_active_user
                current_user = await get_current_active_user()
            
            user_role = current_user.get("role")
            if user_role not in ROLE_PERMISSIONS:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Недостаточно прав"
                )
            
            if permission not in ROLE_PERMISSIONS[user_role]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Недостаточно прав"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator