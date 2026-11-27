[![PyPI](https://img.shields.io/pypi/v/demantoid?style=flat-square&color=059669)](https://pypi.org/project/demantoid/)
[![Downloads](https://img.shields.io/pepy/dt/demantoid?style=flat-square&color=059669)](https://pepy.tech/project/demantoid)
[![License](https://img.shields.io/github/license/suboty/demantoid?style=flat-square&color=059669)](https://github.com/suboty/demantoid/blob/main/LICENSE)

![C](https://img.shields.io/badge/C-C11-059669?style=flat-square&logo=c&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13+-059669?style=flat-square&logo=python&logoColor=white)
![TimescaleDB](https://img.shields.io/badge/Database-TimescaleDB-059669?style=flat-square)

[![Build](https://img.shields.io/github/actions/workflow/status/suboty/demantoid/build.yml?style=flat-square)](https://github.com/suboty/demantoid/actions)
[![Contributions](https://img.shields.io/badge/Contributions-Welcome-059669?style=flat-square)](https://github.com/suboty/demantoid/issues)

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
