import os
from typing import Any, Dict, Iterable, Optional

VALID_ROLES = {"Donor", "NGO", "Admin", "WarehouseOperator"}


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.status_code = status_code


def _get_header(headers: Optional[Dict[str, str]], name: str) -> Optional[str]:
    if not headers:
        return None
    target = name.lower()
    for k, v in headers.items():
        if k.lower() == target:
            return v
    return None


def get_user_claims(event: Dict[str, Any]) -> Dict[str, Any]:
    """Extract normalized user claims from local dev headers or Cognito authorizer."""
    if os.getenv("LOCAL_DEV") == "1":
        headers = event.get("headers") or {}
        role = _get_header(headers, "X-Dev-Role") or "Admin"
        if role not in VALID_ROLES:
            raise AuthError(f"Invalid X-Dev-Role '{role}'. Must be one of {sorted(VALID_ROLES)}", 403)
        user_id = _get_header(headers, "X-Dev-User-Id") or f"local-{role.lower()}-1"
        email = _get_header(headers, "X-Dev-Email") or f"{role.lower()}@warmshare.local"
        return {
            "sub": user_id,
            "email": email,
            "role": role,
            "groups": [role],
        }

    # AWS API Gateway (REST v1 or HTTP v2)
    authorizer = (event.get("requestContext") or {}).get("authorizer") or {}
    claims = authorizer.get("claims") or (authorizer.get("jwt") or {}).get("claims")
    if not claims:
        raise AuthError("Unauthorized: missing Cognito claims", 401)

    raw_groups = claims.get("cognito:groups", [])
    if isinstance(raw_groups, str):
        groups = [g.strip() for g in raw_groups.strip("[]").split(",") if g.strip()]
    else:
        groups = list(raw_groups)

    role = claims.get("custom:role") or (groups[0] if groups else None)
    if not role or role not in VALID_ROLES:
        raise AuthError("Forbidden: user has no valid role", 403)

    return {
        "sub": claims.get("sub", ""),
        "email": claims.get("email", ""),
        "role": role,
        "groups": groups,
    }


def require_roles(claims: Dict[str, Any], allowed_roles: Iterable[str]) -> None:
    """Raise 403 AuthError if the user's role is not in allowed_roles."""
    allowed = set(allowed_roles)
    if claims.get("role") not in allowed:
        raise AuthError(
            f"Forbidden: role '{claims.get('role')}' requires one of {sorted(allowed)}",
            status_code=403,
        )
