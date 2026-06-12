from fastapi import HTTPException, status


class DocMindError(Exception):
    """Base exception for all DocMind errors."""


class DocumentNotFoundError(DocMindError):
    def __init__(self, document_id: str) -> None:
        super().__init__(f"Document '{document_id}' not found")
        self.document_id = document_id


class DocumentProcessingError(DocMindError):
    def __init__(self, document_id: str, reason: str) -> None:
        super().__init__(f"Failed to process document '{document_id}': {reason}")
        self.document_id = document_id
        self.reason = reason


class FileTooLargeError(DocMindError):
    def __init__(self, size_bytes: int, max_bytes: int) -> None:
        super().__init__(
            f"File size {size_bytes / 1024 / 1024:.1f}MB exceeds limit of {max_bytes / 1024 / 1024:.0f}MB"
        )


class UnsupportedFileTypeError(DocMindError):
    def __init__(self, content_type: str) -> None:
        super().__init__(f"Unsupported file type: '{content_type}'")
        self.content_type = content_type


class SessionNotFoundError(DocMindError):
    def __init__(self, session_id: str) -> None:
        super().__init__(f"Session '{session_id}' not found")
        self.session_id = session_id


class RetrievalError(DocMindError):
    pass


class EmbeddingError(DocMindError):
    pass


# HTTP exception helpers
def http_not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def http_bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def http_unprocessable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


def http_internal(detail: str = "Internal server error") -> HTTPException:
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
