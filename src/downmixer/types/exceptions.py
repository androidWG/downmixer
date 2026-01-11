from __future__ import annotations


class NotInitializedError(BaseException):
    pass


class UnsupportedException(BaseException):
    pass


class IncompleteSupportWarning(Warning):
    pass
