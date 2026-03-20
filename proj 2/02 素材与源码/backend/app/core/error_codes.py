ERROR_CODE_BY_STATUS = {
    400: 1400,
    401: 1401,
    403: 1403,
    404: 1404,
    422: 1422,
    429: 1429,
    500: 1500,
}


def code_for_status(status_code: int) -> int:
    return ERROR_CODE_BY_STATUS.get(status_code, 1500)
