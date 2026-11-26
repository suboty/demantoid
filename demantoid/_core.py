import ctypes
import platform
from enum import IntEnum
from pathlib import Path

_platform = platform.system()

match _platform:
    case "Darwin":
        lib_name = "libdemantoid.dylib"
    case "Linux":
        lib_name = "libdemantoid.so"
    case "Windows":
        lib_name = "demantoid.dll"
    case _:
        raise OSError(f"Unsupported platform: {_platform}")


_package_dir = Path(__file__).resolve().parent

_possible_paths = [
    _package_dir / lib_name,
    _package_dir / ".." / ".." / "build" / lib_name,
    _package_dir / ".." / "build" / lib_name,
]

_lib_path = next(
    (
        path.resolve()
        for path in _possible_paths
        if path.is_file()
    ),
    None
)

if _lib_path is None:
    raise OSError(f"Could not find {lib_name}")

_lib = ctypes.CDLL(str(_lib_path))


# Native data types.

class DemantoidConn(ctypes.Structure):
    """Opaque Demantoid connection structure."""


DemantoidConnPtr = ctypes.POINTER(DemantoidConn)


class DemantoidWriteMode(IntEnum):
    """Available metric writing modes."""

    INSERT = 0
    BATCH_INSERT = 1
    COPY_TEXT = 2
    COPY_BINARY = 3


class DemantoidMetric(ctypes.Structure):
    """Native metric structure."""

    _fields_ = [
        ("pop_number", ctypes.c_int),
        ("metric_name", ctypes.c_char_p),
        ("metric_value", ctypes.c_double),
    ]


DemantoidMetricPtr = ctypes.POINTER(DemantoidMetric)


# Native function signatures.

_lib.demantoid_connect.argtypes = [
    ctypes.c_char_p
]
_lib.demantoid_connect.restype = DemantoidConnPtr

_lib.demantoid_close.argtypes = [
    DemantoidConnPtr
]
_lib.demantoid_close.restype = None

_lib.create_experiment.argtypes = [
    DemantoidConnPtr,
    ctypes.c_char_p
]
_lib.create_experiment.restype = ctypes.c_bool

_lib.create_run.argtypes = [
    DemantoidConnPtr,
    ctypes.c_char_p
]
_lib.create_run.restype = ctypes.c_bool

_lib.create_run_json.argtypes = [
    DemantoidConnPtr,
    ctypes.c_char_p
]
_lib.create_run_json.restype = ctypes.c_bool

_lib.finish_run.argtypes = [
    DemantoidConnPtr
]
_lib.finish_run.restype = ctypes.c_bool

_lib.set_write_mode.argtypes = [
    DemantoidConnPtr,
    ctypes.c_int
]
_lib.set_write_mode.restype = ctypes.c_bool

_lib.set_batch_size.argtypes = [
    DemantoidConnPtr,
    ctypes.c_size_t
]
_lib.set_batch_size.restype = ctypes.c_bool

_lib.flush_metrics.argtypes = [
    DemantoidConnPtr
]
_lib.flush_metrics.restype = ctypes.c_bool

_lib.add_metric.argtypes = [
    DemantoidConnPtr,
    ctypes.c_int,
    ctypes.c_char_p,
    ctypes.c_double
]
_lib.add_metric.restype = ctypes.c_bool

_lib.add_metrics.argtypes = [
    DemantoidConnPtr,
    DemantoidMetricPtr,
    ctypes.c_size_t
]
_lib.add_metrics.restype = ctypes.c_bool


# Public Python API.

def demantoid_connect(
    connection_info: str
) -> DemantoidConnPtr:
    """Establish a connection to the database."""

    return _lib.demantoid_connect(
        connection_info.encode("utf-8")
    )


def demantoid_close(
    conn: DemantoidConnPtr
) -> None:
    """Close the database connection."""

    _lib.demantoid_close(conn)


def create_experiment(
    conn: DemantoidConnPtr,
    experiment_info: str
) -> bool:
    """Create or select an experiment."""

    return _lib.create_experiment(
        conn,
        experiment_info.encode("utf-8")
    )


def create_run(
    conn: DemantoidConnPtr,
    run_info: str
) -> bool:
    """Create a new run using key-value parameters."""

    return _lib.create_run(
        conn,
        run_info.encode("utf-8")
    )


def create_run_json(
    conn: DemantoidConnPtr,
    run_json: str
) -> bool:
    """Create a new run using JSON parameters."""

    return _lib.create_run_json(
        conn,
        run_json.encode("utf-8")
    )


def finish_run(
    conn: DemantoidConnPtr
) -> bool:
    """Finish the current run."""

    return _lib.finish_run(conn)


def set_write_mode(
    conn: DemantoidConnPtr,
    mode: DemantoidWriteMode
) -> bool:
    """Set the metric writing mode."""

    return _lib.set_write_mode(
        conn,
        int(mode)
    )


def set_batch_size(
    conn: DemantoidConnPtr,
    size: int
) -> bool:
    """Set the maximum metric batch size."""

    if size <= 0:
        raise ValueError("Batch size must be positive")

    return _lib.set_batch_size(
        conn,
        size
    )


def flush_metrics(
    conn: DemantoidConnPtr
) -> bool:
    """Write buffered metrics to the database."""

    return _lib.flush_metrics(conn)


def add_metric(
    conn: DemantoidConnPtr,
    pop_number: int,
    metric_name: str,
    metric_value: float
) -> bool:
    """Record a single metric."""

    return _lib.add_metric(
        conn,
        pop_number,
        metric_name.encode("utf-8"),
        metric_value
    )


def add_metrics(
    conn: DemantoidConnPtr,
    metrics: DemantoidMetricPtr,
    count: int
) -> bool:
    """Record multiple metrics."""

    if count < 0:
        raise ValueError("Metric count cannot be negative")

    return _lib.add_metrics(
        conn,
        metrics,
        count
    )
