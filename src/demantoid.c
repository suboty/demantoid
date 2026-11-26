#include "demantoid.h"
#include <libpq-fe.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <inttypes.h>
#include <errno.h>
#include <ctype.h>
#include <float.h>
#include <math.h>
#include <limits.h>
#include <locale.h>

typedef struct {
    int pop;
    char *name;
    double value;
} Metric;

struct DemantoidConn {
    PGconn *pg;
    int64_t experiment_id;
    int64_t run_id;
    DemantoidWriteMode mode;
    size_t batch_size, count;
    Metric *items;
    bool failed;
};

static PGresult *query(
    PGconn *pg,
    const char *sql,
    int n,
    const char *const *params,
    ExecStatusType expected
) {
    PGresult *r = PQexecParams(pg, sql, n, NULL, params, NULL, NULL, 0);
    if (!r || PQresultStatus(r) != expected) {
        fprintf(
            stderr, "[demantoid | ERROR] %s\n",
            r ? PQresultErrorMessage(r) : PQerrorMessage(pg)
        );
        if (r)
            PQclear(r);
        return NULL;
    }
    return r;
}

static bool command(
    PGconn *pg,
    const char *sql,
    int n,
    const char *const *p
) {
    PGresult *r = query(pg, sql, n, p, PGRES_COMMAND_OK);
    if (!r) return false;
    PQclear(r);
    return true;
}

static int64_t returned_id(PGresult *r) {
    if (!r)
        return 0;
    int64_t id = 0;
    if (PQntuples(r) == 1 && !PQgetisnull(r, 0, 0)) {
        const char *s = PQgetvalue(r, 0, 0);
        char *end;
        errno = 0;
        intmax_t v = strtoimax(s, &end, 10);
        if (!errno && end != s && !*end && v > 0 && v <= INT64_MAX)
            id = (int64_t)v;
    }
    PQclear(r);
    return id;
}

static bool init_schema(PGconn *pg) {
    if (!command(pg, "BEGIN", 0, NULL))
        return false;

    PGresult *r = query(
        pg,
        "SELECT pg_advisory_xact_lock(741925031)",
        0,
        NULL,
        PGRES_TUPLES_OK
    );
    if (!r)
        goto rollback;
    PQclear(r);

    r = query(
        pg,
        "SELECT 1 FROM pg_extension WHERE extname='timescaledb'",
        0,
        NULL,
        PGRES_TUPLES_OK
    );
    if (!r)
        goto rollback;
    bool installed = PQntuples(r) == 1;
    PQclear(r);

    if (!installed && !command(
        pg,
        "CREATE EXTENSION IF NOT EXISTS timescaledb",
        0,
        NULL
    ))
        goto rollback;

    if (!command(
        pg,
        "CREATE TABLE IF NOT EXISTS demantoid_experiments ("
        "id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, name TEXT NOT NULL UNIQUE, "
        "created_at TIMESTAMPTZ NOT NULL DEFAULT now())",
        0,
        NULL
    )) goto rollback;

    if (!command(
        pg,
        "CREATE TABLE IF NOT EXISTS demantoid_runs ("
        "id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, "
        "experiment_id BIGINT NOT NULL REFERENCES demantoid_experiments(id), "
        "parameters JSONB NOT NULL CHECK(jsonb_typeof(parameters)='object'), "
        "started_at TIMESTAMPTZ NOT NULL DEFAULT now(), finished_at TIMESTAMPTZ)",
        0,
        NULL
    )) goto rollback;

    if (!command(
        pg,
        "CREATE TABLE IF NOT EXISTS demantoid_metrics ("
        "time TIMESTAMPTZ NOT NULL DEFAULT now(), run_id BIGINT NOT NULL REFERENCES demantoid_runs(id), "
        "pop_id INTEGER NOT NULL, metric_name TEXT NOT NULL, metric_value DOUBLE PRECISION NOT NULL)",
        0,
        NULL
    )) goto rollback;

    r = query(
        pg,
        "SELECT create_hypertable('demantoid_metrics'::regclass, 'time', if_not_exists => TRUE)",
        0,
        NULL,
        PGRES_TUPLES_OK
    );
    if (!r)
        goto rollback;
    PQclear(r);

    if (!command(
        pg,
        "CREATE INDEX IF NOT EXISTS demantoid_runs_experiment_idx "
        "ON demantoid_runs(experiment_id)",
        0,
        NULL
    ) ||
        !command(
            pg,
            "CREATE INDEX IF NOT EXISTS demantoid_runs_parameters_idx "
            "ON demantoid_runs USING GIN(parameters)",
            0,
            NULL
        ) ||
        !command(
            pg,
            "CREATE INDEX IF NOT EXISTS demantoid_metrics_run_idx "
            "ON demantoid_metrics(run_id, metric_name, pop_id)",
            0, NULL)
    ) goto rollback;
    if (command(pg, "COMMIT", 0, NULL))
        return true;

rollback:
    command(pg, "ROLLBACK", 0, NULL);
    return false;
}

DemantoidConn *demantoid_connect(const char *conninfo) {
    if (!conninfo) {
        fprintf(stderr, "[demantoid | ERROR] Connection info is NULL\n");
        return NULL;
    }

    PGconn *pg = PQconnectdb(conninfo);
    if (!pg) return NULL;
    if (PQstatus(pg) != CONNECTION_OK) {
        fprintf(stderr, "[demantoid | ERROR] Connection failed: %s", PQerrorMessage(pg));
        PQfinish(pg);
        return NULL;
    }
    DemantoidConn *conn = calloc(1, sizeof *conn);
    if (!conn) {
        PQfinish(pg);
        return NULL;
    }
    conn->pg = pg;
    conn->batch_size = 1000;
    return conn;
}

void demantoid_close(DemantoidConn *conn) {
    if (!conn) return;
    if (conn->count)
        fprintf(
            stderr,
            "[demantoid | ERROR] Discarding %zu pending metrics\n",
            conn->count
        );
    for (size_t i=0; i<conn->count; ++i)
        free(conn->items[i].name);
    free(conn->items);
    PQfinish(conn->pg);
    free(conn);
}

typedef struct {
    char *s;
    size_t len,
    cap;
} Buffer;

static bool append(Buffer *b, const char *s, size_t n) {
    if (n >= SIZE_MAX - b->len)
        return false;
    size_t need = b->len + n + 1;
    if (need > b->cap) {
        size_t cap = b->cap ? b->cap : 64;
        while (cap < need) { if (cap > SIZE_MAX/2) { cap = need; break; } cap *= 2; }
        char *p = realloc(b->s, cap);
        if (!p) return false;
        b->s = p; b->cap = cap;
    }
    memcpy(b->s + b->len, s, n);
    b->len += n; b->s[b->len] = 0;
    return true;
}

static bool put(Buffer *b, char c) {
    return append(b, &c, 1);
}

static bool json_string(Buffer *b, const char *s) {
    if (!put(b, '"'))
        return false;

    for (; *s; ++s) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') {
            if (!put(b, '\\') || !put(b, (char)c))
                return false;
        }
        else if (c < 32) {
            char tmp[7];
            snprintf(tmp, sizeof tmp, "\\u%04x", (unsigned)c);
            if (!append(b, tmp, 6))
                return false;
        }
        else if (!put(b, (char)c))
            return false;
    }
    return put(b, '"');
}

static bool digit(char c) {
    return c >= '0' && c <= '9';
}

static bool json_number(const char *p) {
    if (*p == '-')
        ++p;
    if (*p == '0')
        ++p;
    else {
        if (!digit(*p))
            return false;
        while (digit(*p))
            ++p;
    }
    if (*p == '.') {
        ++p;
        if (!digit(*p))
            return false;
        while (digit(*p))
            ++p;
    }
    if (*p == 'e' || *p == 'E') {
        ++p;
        if (*p == '+' || *p == '-')
            ++p;
        if (!digit(*p))
            return false;
        while (digit(*p))
            ++p;
    }
    return !*p;
}

static void spaces(const char **p) {
    while (isspace((unsigned char)**p))
        ++*p;
}

static bool pair(const char **p, Buffer *key, Buffer *value, bool *quoted) {
    spaces(p);
    while (**p && **p != '=' && !isspace((unsigned char)**p)) {
        if (!put(key, *(*p)++))
            return false;
    }
    if (!key->len || **p != '=')
        return false;
    ++*p;
    char q = **p;
    *quoted = q == '\'' || q == '"';
    if (*quoted) ++*p;
    while (**p && (*quoted ? **p != q : !isspace((unsigned char)**p))) {
        if (**p == '\\') {
            ++*p;
            if (!**p)
                return false;
        }
        if (!put(value, *(*p)++))
            return false;
    }
    if (*quoted) {
        if (**p != q)
            return false;
        ++*p;
        if (**p && !isspace((unsigned char)**p))
            return false;
    }
    else if (!value->len)
        return false;
    return append(value, "", 0);
}

static char *parse_parameters(const char *p) {
    if (!p) return NULL;
    Buffer out = {0}, key = {0}, value = {0}, seen = {0};
    bool first = true;
    if (!put(&out, '{')) goto fail;
    spaces(&p);
    while (*p) {
        bool quoted;
        key.len = value.len = 0;
        if (!pair(&p, &key, &value, &quoted))
            goto fail;
        for (size_t i = 0; i < seen.len; i += strlen(seen.s+i)+1)
            if (!strcmp(seen.s+i, key.s))
                goto fail;
        if (!append(&seen, key.s, key.len+1))
            goto fail;
        if ((!first && !put(&out, ',')) || !json_string(&out, key.s) || !put(&out, ':'))
            goto fail;
        if (!quoted &&
            (json_number(value.s)
                || !strcmp(value.s,"true")
                || !strcmp(value.s,"false")
                || !strcmp(value.s,"null")
            )
        ) {
            if (!append(&out, value.s, value.len))
                goto fail;
        } else if (!json_string(&out, value.s))
            goto fail;
        first = false;
        spaces(&p);
    }
    if (!put(&out, '}')) goto fail;
    free(key.s); free(value.s); free(seen.s);
    return out.s;
fail:
    free(out.s); free(key.s); free(value.s); free(seen.s);
    fprintf(stderr, "[demantoid | ERROR] Invalid parameters or allocation failure\n");
    return NULL;
}

bool create_experiment(DemantoidConn *conn, const char *info) {
    if (!conn || !info || conn->run_id)
        return false;
    Buffer key = {0}, name = {0};
    bool quoted, ok = false;
    if (!pair(&info, &key, &name, &quoted) || strcmp(key.s, "tablename") || !name.len)
        goto cleanup;
    spaces(&info);
    if (*info) {
        fprintf(stderr,"[demantoid | ERROR] Pass run parameters to create_run\n");
        goto cleanup;
    }
    if (!init_schema(conn->pg))
        goto cleanup;
    const char *params[] = {name.s};
    int64_t id = returned_id(query(conn->pg,
        "INSERT INTO demantoid_experiments(name) VALUES($1) "
        "ON CONFLICT(name) DO UPDATE SET name=EXCLUDED.name RETURNING id",
        1,
        params,
        PGRES_TUPLES_OK)
    );
    if (!id)
        goto cleanup;
    conn->experiment_id = id;
    ok = true;

cleanup:
    free(key.s);
    free(name.s);
    return ok;
}

bool create_run_json(DemantoidConn *conn, const char *json) {
    if (!conn || !conn->experiment_id || !json)
        return false;
    char id[32];
    snprintf(id, sizeof id, "%" PRId64, conn->experiment_id);
    const char *p[] = {id, json};
    int64_t run = returned_id(query(conn->pg,
        "INSERT INTO demantoid_runs(experiment_id,parameters) VALUES($1,$2::jsonb) RETURNING id",
        2,
        p,
        PGRES_TUPLES_OK
    ));
    if (!run)
        return false;
    conn->run_id = run;
    return true;
}

bool create_run(DemantoidConn *conn, const char *info) {
    if (!conn || !conn->experiment_id)
        return false;
    char *json = parse_parameters(info);
    if (!json)
        return false;
    bool ok = create_run_json(conn, json);
    free(json);
    return ok;
}

bool finish_run(DemantoidConn *conn) {
    if (!conn || !conn->run_id || !flush_metrics(conn))
        return false;
    char id[32];
    snprintf(id, sizeof id,"%" PRId64, conn->run_id);
    const char *p[] = {id};
    int64_t finished = returned_id(query(conn->pg,
        "UPDATE demantoid_runs SET finished_at=clock_timestamp() "
        "WHERE id=$1 AND finished_at IS NULL RETURNING id",
        1,
        p,
        PGRES_TUPLES_OK
    ));
    if (!finished)
        return false;
    conn->run_id = 0;
    return true;
}

bool set_batch_size(DemantoidConn *c, size_t n) {
    if (!c || c->run_id || !n || n > 10000)
        return false;
    free(c->items);
    c->items = NULL;
    c->batch_size = n;
    return true;
}

bool set_write_mode(DemantoidConn *c, DemantoidWriteMode mode) {
    if (!c || c->run_id || mode < DEMANTOID_INSERT || mode > DEMANTOID_COPY_BINARY)
        return false;
    c->mode = mode;
    return true;
}

static void network_bytes(unsigned char *out, uint64_t v, unsigned n) {
    for (unsigned i=0; i<n; ++i)
        out[i]=(unsigned char)(v >> (8*(n-1-i)));
}

static uint64_t double_bits(double value) {
    _Static_assert(
        sizeof(double)==8 && FLT_RADIX==2 && DBL_MANT_DIG==53 && DBL_MAX_EXP==1024,
        "IEEE binary64 required"
    );
    uint64_t bits;
    memcpy(&bits, &value, 8);
    return bits;
}

static bool binary_int(Buffer *b, uint64_t v, unsigned n) {
    unsigned char bytes[8];
    network_bytes(bytes, v, n);
    return append(b, (const char *)bytes, n);
}

static bool write_insert(DemantoidConn *c, const Metric *m, size_t n) {
    Buffer sql = {0};
    bool ok = false;
    size_t count = 1+3*n;
    const char **params=calloc(count, sizeof *params);
    int *lengths = calloc(count, sizeof *lengths), *formats=calloc(count, sizeof *formats);
    unsigned char *bytes = malloc(8 + 12 * n);
    PGresult *r = NULL;

    if (!params || !lengths || !formats || !bytes)
        goto cleanup;

    const char *prefix="INSERT INTO demantoid_metrics(run_id,pop_id,metric_name,metric_value) VALUES";
    if (!append(&sql, prefix, strlen(prefix)))
        goto cleanup;

    network_bytes(bytes, (uint64_t)c->run_id, 8);
    params[0] = (const char *)bytes;
    lengths[0] = 8;
    formats[0] = 1;

    for (size_t i=0;i<n;++i) {
        size_t j=1+3*i; char part[100];
        int len=snprintf(
            part,
            sizeof part,
            "%s($1::bigint,$%zu::int,$%zu::text,$%zu::float8)",i?",":"",
            j+1,
            j+2,
            j+3
        );
        if (len<0 || (size_t)len>=sizeof part || !append(&sql, part, (size_t)len))
            goto cleanup;
        unsigned char *p = bytes + 8 + 12 * i;
        network_bytes(p, (uint32_t)m[i].pop, 4);
        network_bytes(p+4, double_bits(m[i].value), 8);
        params[j] = (const char *)p;
        lengths[j] = 4;
        formats[j] = 1;
        params[j+1] = m[i].name;
        params[j+2] = (const char *)(p + 4);
        lengths[j+2]=8;
        formats[j+2]=1;
    }
    r=PQexecParams(c->pg,sql.s,(int)count,NULL,params,lengths,formats,0);
    ok=r && PQresultStatus(r)==PGRES_COMMAND_OK;
    if (!ok)
        fprintf(
            stderr,
            "[demantoid | ERROR] %s\n",
            r ? PQresultErrorMessage(r) : PQerrorMessage(c->pg)
        );

cleanup:
    if (r)
        PQclear(r);
    free(sql.s);
    free(params);
    free(lengths);
    free(formats);
    free(bytes);
    return ok;
}

static bool copy_escape(Buffer *b, const char *s) {
    for (;*s;++s) {
        const char *escape=NULL;
        switch (*s) {
            case '\\': escape="\\\\"; break;
            case '\t': escape="\\t"; break;
            case '\n': escape="\\n"; break;
            case '\r': escape="\\r"; break;
            case '\b': escape="\\b"; break;
            case '\f': escape="\\f"; break;
            case '\v': escape="\\v"; break;
        }
        if (escape ? !append(b,escape,2) : !put(b,*s))
            return false;
    }
    return true;
}


static bool text_double(Buffer *b,double v) {
    char tmp[128];
    int n = snprintf(tmp, sizeof tmp, "%.17g", v);
    if (n<0 || (size_t)n>=sizeof tmp)
        return false;

    const char *dp = localeconv()->decimal_point;
    const char *at = (*dp && strcmp(dp,".")) ? strstr(tmp,dp) : NULL;
    if (!at)
        return append(b, tmp, (size_t)n);
    return append(b,tmp,(size_t)(at-tmp)) && put(b,'.') && append(b, at+strlen(dp), strlen(at+strlen(dp)));
}

static bool encode_text(Buffer *b,int64_t run,const Metric *m,size_t n) {
    for (size_t i=0;i<n;++i) {
        char prefix[80];
        int len=snprintf(prefix, sizeof prefix, "%" PRId64 "\t%d\t", run, m[i].pop);
        if (len<0 || (size_t)len>=sizeof prefix || !append(b,prefix,(size_t)len) ||
            !copy_escape(b, m[i].name) || !put(b, '\t') || !text_double(b, m[i].value) || !put(b, '\n'))
        return false;
    }
    return true;
}

static bool encode_binary(Buffer *b,int64_t run,const Metric *m,size_t n) {
    static const char signature[] = "PGCOPY\n\377\r\n\0";
    if (!append(b,signature,11) || !binary_int(b,0,4) || !binary_int(b,0,4))
        return false;
    for (size_t i=0;i<n;++i) {
        size_t len=strlen(m[i].name);
        if (len>INT32_MAX || !binary_int(b,4,2) ||
            !binary_int(b,8,4) || !binary_int(b,(uint64_t)run,8) ||
            !binary_int(b,4,4) || !binary_int(b,(uint32_t)m[i].pop,4) ||
            !binary_int(b,len,4) || !append(b,m[i].name,len) ||
            !binary_int(b,8,4) || !binary_int(b,double_bits(m[i].value),8))
        return false;
    }
    return binary_int(b,UINT16_MAX,2);
}

static bool write_copy(DemantoidConn *c,const Metric *m,size_t n,bool binary) {
    Buffer b={0};
    bool ok=false;
    if (!(binary ? encode_binary(&b, c->run_id, m, n) : encode_text(&b, c->run_id, m, n)))
        goto cleanup;
    PGresult *r=PQexec(c->pg, binary?
        "COPY demantoid_metrics(run_id,pop_id,metric_name,metric_value) FROM STDIN WITH (FORMAT binary)":
        "COPY demantoid_metrics(run_id,pop_id,metric_name,metric_value) FROM STDIN WITH (FORMAT text)");
    if (!r || PQresultStatus(r)!=PGRES_COPY_IN) {
        fprintf(
            stderr,
            "[demantoid | ERROR] %s\n",
            r ? PQresultErrorMessage(r) : PQerrorMessage(c->pg)
        );
        if (r)
            PQclear(r);
        goto cleanup;
    }
    PQclear(r);

    bool sent=true;
    for (size_t pos=0;pos<b.len;) {
        size_t chunk=b.len-pos;
        if (chunk>65536)
            chunk=65536;
        if (PQputCopyData(c->pg, b.s+pos, (int)chunk)!=1) {
            sent=false;
            break;
        }
        pos += chunk;
    }

    if (PQputCopyEnd(c->pg, sent ? NULL : "Client COPY failure")!=1) {
        fprintf(
            stderr,
            "[demantoid | ERROR] COPY end: %s\n",
            PQerrorMessage(c->pg)
        );
        goto cleanup;
    }
    bool completed=false;
    while ((r=PQgetResult(c->pg))!=NULL) {
        if (PQresultStatus(r)==PGRES_COMMAND_OK)
            completed=true;
        else {
            sent=false;
            fprintf(
                stderr,
                "[demantoid | ERROR] %s\n",
                PQresultErrorMessage(r)
            );
        }
        PQclear(r);
    }
    ok=sent && completed && PQstatus(c->pg)==CONNECTION_OK;

cleanup:
    free(b.s); return ok;
}

bool flush_metrics(DemantoidConn *c) {
    if (!c || !c->run_id || c->failed)
        return false;
    if (!c->count)
        return true;
    bool ok;
    switch (c->mode) {
        case DEMANTOID_INSERT:
        case DEMANTOID_BATCH_INSERT:
            ok = write_insert(c, c->items, c->count);
            break;
        case DEMANTOID_COPY_TEXT:
            ok = write_copy(c, c->items, c->count, false);
            break;
        case DEMANTOID_COPY_BINARY:
            ok = write_copy(c, c->items, c->count, true);
            break;
        default:
            return false;
    }
    if (!ok) {
        c->failed=true;
        return false;
    }
    for (size_t i=0;i<c->count;++i)
        free(c->items[i].name);
    c->count=0;
    return true;
}

bool add_metric(DemantoidConn *c,int pop, const char *name, double value) {
    if (!c || !c->run_id || c->failed || pop<0
        || (uintmax_t)pop>INT32_MAX || !name || !*name || !isfinite(value))
        return false;
    if (c->mode==DEMANTOID_INSERT) {
        Metric m = {pop, (char *)name, value};
        bool ok = write_insert(c, &m, 1);
        if (!ok)
            c->failed = true;
        return ok;
    }
    if (!c->items) {
        c->items=calloc(c->batch_size, sizeof *c->items);
        if (!c->items)
            return false;
    }
    size_t len=strlen(name);
    if (len>INT32_MAX)
        return false;
    char *copy = malloc(len+1);
    if (!copy)
        return false;
    memcpy(copy, name, len+1);
    c->items[c->count++] = (Metric){pop, copy, value};
    return c->count<c->batch_size || flush_metrics(c);
}

bool add_metrics(DemantoidConn *c,const DemantoidMetric *m,size_t n) {
    if (!c || !c->run_id || c->failed || (!m && n))
        return false;
    for (size_t i=0;i<n;++i)
        if (!add_metric(c,m[i].pop_number, m[i].metric_name, m[i].metric_value))
            return false;
    return true;
}
