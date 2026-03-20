from app.schemas.common import ErrorResponse


ERROR_401 = {401: {"model": ErrorResponse, "description": "Unauthorized"}}
ERROR_403 = {403: {"model": ErrorResponse, "description": "Forbidden"}}
ERROR_404 = {404: {"model": ErrorResponse, "description": "Not found"}}
ERROR_422 = {422: {"model": ErrorResponse, "description": "Validation failed"}}
ERROR_500 = {500: {"model": ErrorResponse, "description": "Internal server error"}}
