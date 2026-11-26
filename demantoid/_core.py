import ctypes
import os
import platform
from pathlib import Path

_platform = platform.system()

match _platform:
    case "Darwin":
        lib_name = "libdemantoid.so"
    case "Windows":
        lib_name = "demantoid.dll"
    case _:
        lib_name = "libdemantoid.so"

_possible_paths = [
    Path(os.path.dirname(__file__), lib_name),
    Path(os.path.dirname(__file__), "..", "..", "build", lib_name),
]

_lib_path = None
for p in _possible_paths:
    if os.path.exists(p):
        _lib_path = os.path.abspath(p)
        break

if _lib_path is None:
    raise OSError(
        f"Could not find {lib_name}!"
    )

_lib = ctypes.CDLL(_lib_path)

class DemantoidConn(ctypes.Structure):
    pass

DemantoidConnPtr = ctypes.POINTER(DemantoidConn)

class DemantoidWriteMode(ctypes.c_char_p):
    pass

class DemantoidMetric(ctypes.Structure):
    pass

DemantoidMetricPtr = ctypes.POINTER(DemantoidMetric)

_lib.demantoid_connect.argtypes = [ctypes.c_char_p]
_lib.demantoid_connect.restype = DemantoidConnPtr

_lib.demantoid_close.argtypes = [DemantoidConnPtr]
_lib.demantoid_close.restype = None

_lib.create_experiment.argtypes = [DemantoidConnPtr, ctypes.c_char_p]
_lib.create_experiment.restype = ctypes.c_bool

_lib.create_run.argtypes = [DemantoidConnPtr, ctypes.c_char_p]
_lib.create_run.restype = ctypes.c_bool

_lib.create_run_json.argtypes = [DemantoidConnPtr, ctypes.c_char_p]
_lib.create_run_json.restype = ctypes.c_bool

_lib.finish_run.argtypes = [DemantoidConnPtr]
_lib.finish_run.restype = ctypes.c_bool

_lib.set_write_mode.argtypes = [DemantoidConnPtr, DemantoidWriteMode]
_lib.set_write_mode.restype = ctypes.c_bool

_lib.set_batch_size.argtypes = [DemantoidConnPtr, ctypes.c_size_t]
_lib.set_batch_size.restype = ctypes.c_bool

_lib.flush_metrics.argtypes = [DemantoidConnPtr]
_lib.flush_metrics.restype = ctypes.c_bool

_lib.add_metric.argtypes = [
    DemantoidConnPtr,
    ctypes.c_int,
    ctypes.c_char_p,
    ctypes.c_float
]
_lib.add_metric.restype = ctypes.c_bool

_lib.add_metrics.argtypes = [
    DemantoidConnPtr,
    DemantoidMetricPtr,
    ctypes.c_size_t
]
_lib.add_metric.restype = ctypes.c_bool

def demantoid_connect(connection_info: str) -> DemantoidConnPtr:
    return _lib.demantoid_connect(connection_info.encode("utf-8"))

def demantoid_close(conn: DemantoidConnPtr) -> None:
    return _lib.demantoid_close(conn)

def create_experiment(conn: DemantoidConnPtr, experiment_info: str) -> bool:
    return _lib.create_experiment(
        conn,
        experiment_info.encode("utf-8")
    )

def create_run(conn: DemantoidConnPtr, run_info: str) -> bool:
    return _lib.create_run(
        conn,
        run_info.encode("utf-8")
    )

def create_run_json(conn: DemantoidConnPtr, run_json: str) -> bool:
    return _lib.create_run_json(
        conn,
        run_json.encode("utf-8")
    )

def finish_run(conn: DemantoidConnPtr) -> bool:
    return _lib.finish_run(conn)

def set_write_mode(
    conn: DemantoidConnPtr,
    mode: DemantoidWriteMode
) -> bool:
    return _lib.set_write_mode(conn, mode)

def set_batch_size(conn: DemantoidConnPtr, size: int) -> bool:
    return _lib.set_batch_size(conn, size)

def flush_metrics(conn: DemantoidConnPtr) -> bool:
    return _lib.flush_metrics(conn)

def add_metric(
    conn: DemantoidConnPtr,
    pop_number: int,
    metric_name: str,
    metric_value: float
) -> bool:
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
    return _lib.add_metrics(
        conn,
        metrics,
        count
    )
