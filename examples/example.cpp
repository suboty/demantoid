#include "demantoid.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;
using Point = vector<double>;

double rastrigin(const Point& x) {
    double result = 0;
    for (double v : x)
        result += v * v - 10 * cos(2 * acos(-1.0) * v) + 10;
    return result;
}

void check(bool ok, const char* message) {
    if (!ok)
        throw runtime_error(message);
}

void optimize(
    DemantoidConn* conn,
    int n,
    double F,
    double CR
) {
    const int dimension = 10, iterations = 2000, seed = 42;

    mt19937 rng(seed);
    uniform_real_distribution<double> initial(-5.12, 5.12), unit(0, 1);
    uniform_int_distribution<int> index(0, n - 1), coordinate(0, dimension - 1);

    vector<Point> population(n, Point(dimension));
    vector<double> fitness(n);

    for (int i = 0; i < n; ++i) {
        for (double& v : population[i])
            v = initial(rng);
        fitness[i] = rastrigin(population[i]);
    }

    string params = "algorithm=DE population_size=" + to_string(n)
        + " dimension=10 iterations=2000 seed=42 F=" + to_string(F)
        + " CR=" + to_string(CR);

    check(
        create_run(conn, params.c_str()),
        "create_run failed"
    );

    for (int generation = 1; generation <= iterations; ++generation) {
        auto next = population;
        auto next_fitness = fitness;

        // DE/rand/1/bin with synchronous selection.
        for (int i = 0; i < n; ++i) {
            int a, b, c;
            do {
                a = index(rng);
            } while (a == i);
            do {
                b = index(rng);
            } while (b == i || b == a);
            do {
                c = index(rng);
            } while (c == i || c == a || c == b);

            Point trial = population[i];
            int forced = coordinate(rng);

            for (int j = 0; j < dimension; ++j)
                if (j == forced || unit(rng) < CR)
                    trial[j] = clamp(population[a][j] + F *
                        (population[b][j] - population[c][j]), -5.12, 5.12);

            double value = rastrigin(trial);
            if (value <= fitness[i]) {
                next[i] = trial;
                next_fitness[i] = value;
            }
        }

        population.swap(next);

        fitness.swap(next_fitness);

        DemantoidMetric metrics[] = {
            {
                generation,
                "best_fitness",
                *min_element(fitness.begin(), fitness.end())
            },
            {
                generation,
                "mean_fitness",
                accumulate(fitness.begin(), fitness.end(), 0.0) / n
            },
            {
                generation,
                "worst_fitness",
                *max_element(fitness.begin(), fitness.end())
            }
        };
        check(
            add_metrics(conn, metrics, 3),
            "add_metrics failed"
        );
    }
    check(
        finish_run(conn),
        "finish_run failed"
    );
    cout << "Population " << n << ": " << *min_element(fitness.begin(), fitness.end()) << endl;
}

int main() {
    try {

        const char *info = "host=localhost \
            port=16543 \
            dbname=demantoid \
            connect_timeout=10 \
            user=demo_user \
            password=demo_password";

        if (!info)
            throw runtime_error("Set DEMANTOID_CONNINFO first");

        unique_ptr<DemantoidConn, decltype(&demantoid_close)> conn(demantoid_connect(info), demantoid_close);
        check(
            bool(conn),
            "Connection failed"
        );
        check(
            create_experiment(conn.get(), "tablename=cpp_de_rastrigin"),
            "create_experiment failed"
        );
        check(
            set_write_mode(conn.get(), DEMANTOID_COPY_BINARY),
            "set_write_mode failed"
        );
        check(
            set_batch_size(conn.get(), 100),
            "set_batch_size failed"
        );
        for (int n : {250, 500, 1000})
            for (double F : {0.5, 0.2, 0.45})
                for (double CR : {0.9, 0.95, 0.99})
                    optimize(
                        conn.get(),
                        n,
                        F,
                        CR
                    );

    } catch (const exception& e) {
        cerr << e.what() << '\n';
        return 1;
    }
}
