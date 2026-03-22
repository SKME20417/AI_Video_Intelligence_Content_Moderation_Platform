from __future__ import annotations

from http import HTTPStatus


class VIPBaseException(Exception):
    """Base exception for all platform domain errors."""

    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, **context: object) -> None:
        self.message = message or self.__class__.message
        self.context = context
        super().__init__(self.message)


# ── Video / Ingestion ────────────────────────────────────────────────────────


class VideoNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "VIDEO_NOT_FOUND"
    message = "The requested video was not found."


class VideoUploadError(VIPBaseException):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "VIDEO_UPLOAD_FAILED"
    message = "Failed to upload video."


class VideoValidationError(VIPBaseException):
    status_code = HTTPStatus.BAD_REQUEST
    error_code = "VIDEO_VALIDATION_FAILED"
    message = "Video failed validation checks."


class VideoSizeLimitExceededError(VIPBaseException):
    status_code = HTTPStatus.REQUEST_ENTITY_TOO_LARGE
    error_code = "VIDEO_SIZE_EXCEEDED"
    message = "Video exceeds the maximum allowed file size."


class VideoDurationLimitExceededError(VIPBaseException):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "VIDEO_DURATION_EXCEEDED"
    message = "Video exceeds the maximum allowed duration."


class UnsupportedVideoFormatError(VIPBaseException):
    status_code = HTTPStatus.UNSUPPORTED_MEDIA_TYPE
    error_code = "UNSUPPORTED_VIDEO_FORMAT"
    message = "The video format is not supported."


class VideoProcessingError(VIPBaseException):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "VIDEO_PROCESSING_FAILED"
    message = "Video processing failed."


# ── Inference / ML ────────────────────────────────────────────────────────────


class InferenceTimeoutError(VIPBaseException):
    status_code = HTTPStatus.GATEWAY_TIMEOUT
    error_code = "INFERENCE_TIMEOUT"
    message = "ML inference timed out."


class InferenceError(VIPBaseException):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "INFERENCE_FAILED"
    message = "ML inference failed."


class ModelNotAvailableError(VIPBaseException):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    error_code = "MODEL_NOT_AVAILABLE"
    message = "The requested ML model is not available."


# ── Moderation ────────────────────────────────────────────────────────────────


class ModerationDecisionNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "MODERATION_DECISION_NOT_FOUND"
    message = "Moderation decision not found."


class ModerationPolicyViolationError(VIPBaseException):
    status_code = HTTPStatus.FORBIDDEN
    error_code = "MODERATION_POLICY_VIOLATION"
    message = "Content violates platform moderation policy."


class PolicyNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "POLICY_NOT_FOUND"
    message = "Moderation policy not found."


class PolicyValidationError(VIPBaseException):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "POLICY_VALIDATION_FAILED"
    message = "Policy configuration is invalid."


# ── Auth / Access ─────────────────────────────────────────────────────────────


class AuthenticationError(VIPBaseException):
    status_code = HTTPStatus.UNAUTHORIZED
    error_code = "AUTHENTICATION_FAILED"
    message = "Authentication failed."


class AuthorizationError(VIPBaseException):
    status_code = HTTPStatus.FORBIDDEN
    error_code = "AUTHORIZATION_FAILED"
    message = "You do not have permission to perform this action."


class InvalidTokenError(VIPBaseException):
    status_code = HTTPStatus.UNAUTHORIZED
    error_code = "INVALID_TOKEN"
    message = "The provided token is invalid or expired."


# ── Storage ───────────────────────────────────────────────────────────────────


class StorageError(VIPBaseException):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "STORAGE_ERROR"
    message = "Object storage operation failed."


class StorageObjectNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "STORAGE_OBJECT_NOT_FOUND"
    message = "The requested object was not found in storage."


# ── User / Tenant ─────────────────────────────────────────────────────────────


class UserNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "USER_NOT_FOUND"
    message = "User not found."


class TenantNotFoundError(VIPBaseException):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "TENANT_NOT_FOUND"
    message = "Tenant not found."


class QuotaExceededError(VIPBaseException):
    status_code = HTTPStatus.TOO_MANY_REQUESTS
    error_code = "QUOTA_EXCEEDED"
    message = "Upload quota has been exceeded."
