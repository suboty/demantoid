#ifndef DEMANTOID_H
#define DEMANTOID_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct DemantoidConn DemantoidConn;

typedef enum {
    DEMANTOID_INSERT,
    DEMANTOID_BATCH_INSERT,
    DEMANTOID_COPY_TEXT,
    DEMANTOID_COPY_BINARY
} DemantoidWriteMode;

typedef struct {
    int pop_number;
    const char *metric_name;
    double metric_value;
} DemantoidMetric;

DemantoidConn *demantoid_connect(
    const char *conninfo
);

bool create_experiment(
    DemantoidConn *conn,
    const char *experimentinfo
);

bool create_run(
    DemantoidConn *conn,
    const char *runinfo
);

bool create_run_json(
    DemantoidConn *conn,
    const char *json
);

bool finish_run(DemantoidConn *conn);

bool set_write_mode(
    DemantoidConn *conn,
    DemantoidWriteMode mode
);

bool set_batch_size(
    DemantoidConn *conn,
    size_t size
);

bool flush_metrics(DemantoidConn *conn);

bool add_metric(
    DemantoidConn *conn,
    int pop_number,
    const char *metric_name,
    double metric_value
);

bool add_metrics(
    DemantoidConn *conn,
    const DemantoidMetric *metrics,
    size_t count
);

void demantoid_close(DemantoidConn *conn);

#ifdef __cplusplus
}
#endif

#endif /* DEMANTOID_H */
