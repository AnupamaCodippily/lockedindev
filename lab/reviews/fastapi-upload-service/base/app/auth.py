from fastapi import Header, HTTPException


def current_user(authorization: str = Header(...)) -> str:
    user = verify_token(authorization.removeprefix("Bearer "))
    if user is None:
        raise HTTPException(status_code=401)
    return user


def verify_token(token: str) -> str | None:
    ...
