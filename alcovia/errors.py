"""The four error codes the brief allows, raised as exceptions."""

FORBIDDEN = "forbidden"
NOT_FOUND = "not_found"
INVALID_REQUEST = "invalid_request"
NEEDS_CLARIFICATION = "needs_clarification"


class ToolError(Exception):
    """A refusal the caller is meant to read and act on."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def forbidden(message):
    return ToolError(FORBIDDEN, message)


def not_found(message):
    return ToolError(NOT_FOUND, message)


def invalid_request(message):
    return ToolError(INVALID_REQUEST, message)


def needs_clarification(message):
    return ToolError(NEEDS_CLARIFICATION, message)
