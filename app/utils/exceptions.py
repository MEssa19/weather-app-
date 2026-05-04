from fastapi import HTTPException


class LocationNotFoundError(HTTPException):
    def __init__(self, query: str):
        super().__init__(
            status_code=404,
            detail=f"Location '{query}' not found. Try a city name, postal code, or lat,lon coordinates.",
        )


class RecordNotFoundError(HTTPException):
    def __init__(self, record_id: int):
        super().__init__(status_code=404, detail=f"Weather record {record_id} not found")


class ExternalAPIError(HTTPException):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(status_code=status_code, detail=message)


class ValidationError(HTTPException):
    def __init__(self, message: str):
        super().__init__(status_code=400, detail=message)


class ServiceUnavailableError(HTTPException):
    def __init__(self, service: str):
        super().__init__(
            status_code=503,
            detail=f"{service} is not configured or temporarily unavailable.",
        )
