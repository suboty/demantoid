<img src="assets/logo.png">

# demantoid v0.2.1

A tiny library for recording evolutionary algorithm metrics into TimescaleDB.

Read about versions [here](CHANGELOG.md).

Now it`s available in:
| OS | Platform |
| - | - |
| Linux | x86_64 |
| Linux | ARM64 |
| MacOS | ARM64 (Apple Silicon) |
| MacOS | 	x86_64 (Intel) |

## How to use

### Metric Ingestion Strategies

| Strategy | Name in `demantoid` | Buffering | Serialization |
| - | - | - | - |
| INSERT | `DEMANTOID_INSERT` | No | SQL parameters |
| BATCH INSERT | `DEMANTOID_BATCH_INSERT` | Yes | SQL parameters |
| COPY TEST | `DEMANTOID_COPY_TEXT` | Yes | Text |
| COPY BINARY | `DEMANTOID_COPY_BINARY` | Yes | Binary |

### C/C++

```c++
DemantoidConn *conn = demantoid_connect(conninfo);

create_experiment(conn, "tablename=DE");

set_write_mode(conn, DEMANTOID_COPY_BINARY);

create_run(conn, "NP=100");

// Optimization loop
add_metric(
conn, 
generation,
"best_fitness", 
fitness
);

finish_run(conn);
demantoid_close(conn);
```

### Python

For installing:
```bash
pip install demantoid
```

For using:
```python
from demantoid import *

conn = demantoid_connect(conninfo)

create_experiment(conn, "tablename=SHADE")

set_write_mode(
    conn,
    DemantoidWriteMode.COPY_BINARY
)

create_run(conn, "NP=100")

# Optimization loop
add_metric(
    conn, generation,
    "best_fitness", fitness
)

finish_run(conn)
demantoid_close(conn)
```
