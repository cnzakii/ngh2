# cython: embedsignature=True, freethreading_compatible=True, language_level=3

from cpython.bytes cimport PyBytes_Check
from libc.stdint cimport uint32_t
from types import MappingProxyType

from .enums import ErrorCode, Setting

# Indexed by wire value; ErrorCode(i) fails at import if a code is ever skipped.
cdef tuple _ERROR_CODES = tuple(ErrorCode(code) for code in range(len(ErrorCode)))
cdef dict _SETTINGS = {setting: setting for setting in Setting}


cdef inline object _error_code(uint32_t value):
    """Return a known wire error code as its enum member."""
    if value < <uint32_t>len(_ERROR_CODES):
        return _ERROR_CODES[value]
    return value


cdef class Event:
    __match_args__ = ()

    def __repr__(self):
        """Return a representation containing the public event fields."""
        names = type(self).__match_args__
        fields = ", ".join(
            f"{name}={getattr(self, name)!r}"
            for name in names
        )
        return f"{type(self).__name__}({fields})"


cdef class RequestReceived(Event):
    __match_args__ = ("stream_id", "headers", "end_stream")

    cdef readonly int stream_id
    cdef readonly tuple headers
    cdef readonly bint end_stream

    def __init__(self, int stream_id, tuple headers, bint end_stream):
        self.stream_id = stream_id
        self.headers = headers
        self.end_stream = end_stream


cdef class ResponseReceived(Event):
    __match_args__ = ("stream_id", "headers", "end_stream")

    cdef readonly int stream_id
    cdef readonly tuple headers
    cdef readonly bint end_stream

    def __init__(self, int stream_id, tuple headers, bint end_stream):
        self.stream_id = stream_id
        self.headers = headers
        self.end_stream = end_stream


cdef class InformationalResponseReceived(Event):
    __match_args__ = ("stream_id", "headers")

    cdef readonly int stream_id
    cdef readonly tuple headers

    def __init__(self, int stream_id, tuple headers):
        self.stream_id = stream_id
        self.headers = headers


cdef class TrailersReceived(Event):
    __match_args__ = ("stream_id", "headers")

    cdef readonly int stream_id
    cdef readonly tuple headers

    def __init__(self, int stream_id, tuple headers):
        self.stream_id = stream_id
        self.headers = headers


cdef class PushedStreamReceived(Event):
    __match_args__ = ("stream_id", "promised_stream_id", "headers")

    cdef readonly int stream_id
    cdef readonly int promised_stream_id
    cdef readonly tuple headers

    def __init__(self, int stream_id, int promised_stream_id, tuple headers):
        self.stream_id = stream_id
        self.promised_stream_id = promised_stream_id
        self.headers = headers


cdef class DataReceived(Event):
    __match_args__ = (
        "stream_id",
        "data",
        "end_stream",
    )

    cdef readonly int stream_id
    cdef readonly object data
    cdef readonly bint end_stream

    def __init__(
        self,
        int stream_id,
        object data,
        bint end_stream,
    ):
        if not PyBytes_Check(data):
            raise TypeError("data must be bytes")
        self.stream_id = stream_id
        self.data = data
        self.end_stream = end_stream


cdef class StreamReset(Event):
    __match_args__ = ("stream_id", "error_code")

    cdef readonly int stream_id
    cdef readonly object error_code

    def __init__(self, int stream_id, uint32_t error_code):
        self.stream_id = stream_id
        self.error_code = _error_code(error_code)


cdef class StreamClosed(Event):
    __match_args__ = ("stream_id", "error_code", "local_error")

    cdef readonly int stream_id
    cdef readonly object error_code
    cdef readonly object local_error

    def __init__(self, int stream_id, uint32_t error_code, object local_error):
        self.stream_id = stream_id
        self.error_code = _error_code(error_code)
        self.local_error = local_error


cdef class SettingsReceived(Event):
    __match_args__ = ("settings",)

    cdef readonly object settings

    def __init__(self, dict settings):
        self.settings = MappingProxyType(
            {_SETTINGS.get(key, key): value for key, value in settings.items()}
        )


cdef class SettingsAcknowledged(Event):
    pass


cdef class PingReceived(Event):
    __match_args__ = ("opaque_data",)

    cdef readonly object opaque_data

    def __init__(self, object opaque_data):
        if not PyBytes_Check(opaque_data):
            raise TypeError("opaque_data must be bytes")
        self.opaque_data = opaque_data


cdef class PingAcknowledged(Event):
    __match_args__ = ("opaque_data",)

    cdef readonly object opaque_data

    def __init__(self, object opaque_data):
        if not PyBytes_Check(opaque_data):
            raise TypeError("opaque_data must be bytes")
        self.opaque_data = opaque_data


cdef class WindowUpdated(Event):
    __match_args__ = ("stream_id", "increment")

    cdef readonly int stream_id
    cdef readonly int increment

    def __init__(self, int stream_id, int increment):
        self.stream_id = stream_id
        self.increment = increment


cdef class GoAwayReceived(Event):
    __match_args__ = ("last_stream_id", "error_code", "debug_data")

    cdef readonly int last_stream_id
    cdef readonly object error_code
    cdef readonly object debug_data

    def __init__(self, int last_stream_id, uint32_t error_code, object debug_data):
        if not PyBytes_Check(debug_data):
            raise TypeError("debug_data must be bytes")
        self.last_stream_id = last_stream_id
        self.error_code = _error_code(error_code)
        self.debug_data = debug_data


cdef class ConnectionClosed(Event):
    __match_args__ = ("error_code", "debug_data")

    cdef readonly object error_code
    cdef readonly object debug_data

    def __init__(self, uint32_t error_code, object debug_data):
        if not PyBytes_Check(debug_data):
            raise TypeError("debug_data must be bytes")
        self.error_code = _error_code(error_code)
        self.debug_data = debug_data


cdef class AltSvcReceived(Event):
    __match_args__ = ("stream_id", "origin", "field_value")

    cdef readonly int stream_id
    cdef readonly object origin
    cdef readonly object field_value

    def __init__(self, int stream_id, object origin, object field_value):
        if not PyBytes_Check(origin):
            raise TypeError("origin must be bytes")
        if not PyBytes_Check(field_value):
            raise TypeError("field_value must be bytes")
        self.stream_id = stream_id
        self.origin = origin
        self.field_value = field_value


cdef class OriginReceived(Event):
    __match_args__ = ("origins",)

    cdef readonly tuple origins

    def __init__(self, tuple origins):
        self.origins = origins


cdef class PriorityUpdateReceived(Event):
    __match_args__ = ("prioritized_stream_id", "field_value")

    cdef readonly int prioritized_stream_id
    cdef readonly object field_value

    def __init__(self, int prioritized_stream_id, object field_value):
        if not PyBytes_Check(field_value):
            raise TypeError("field_value must be bytes")
        self.prioritized_stream_id = prioritized_stream_id
        self.field_value = field_value
