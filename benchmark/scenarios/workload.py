import argparse
import csv
from itertools import count
import json
from pathlib import Path
from random import Random
from time import perf_counter

from locust import User, constant, events, task
from locust.env import Environment
from gevent import sleep
from gevent.event import Event

from benchmark.clients import make_client
from src.config import MUSIC_COUNT, PLAYLIST_COUNT, SEED, USER_COUNT

OPERATIONS = {
    "ListUser": None,
    "ListMusic": None,
    "ListUserPlaylists": USER_COUNT,
    "ListPlaylistMusic": PLAYLIST_COUNT,
    "ListMusicPlaylists": MUSIC_COUNT,
}
WAIT_SECONDS = 0.2
TIMEOUT_SECONDS = 30


def run(technology, address, users, rate, warmup, duration, output, repetition):
    if technology == "grpc":
        from grpc.experimental.gevent import init_gevent

        init_gevent()

    samples = []
    tokens = count()
    ready = []
    setup_errors = []
    start_warmup = Event()
    window = None
    in_flight = peak_in_flight = 0

    @events.request.add_listener
    def collect(request_type, name, response_time, response_length, exception, context, **kwargs):
        if window and window[0] <= context["started"] < window[1]:
            samples.append((name, response_time, response_length, exception is None,
                            str(exception) if exception else ""))

    class CatalogUser(User):
        wait_time = constant(WAIT_SECONDS)

        def on_start(self):
            self.client = None
            self.rng = Random(SEED + 1000 * repetition + next(tokens))
            self.operations = []
            try:
                self.client = make_client(technology, address)
                ready.append(self)
            except Exception as error:
                setup_errors.append(str(error))
                raise

        def on_stop(self):
            if self.client is not None:
                self.client.close()

        @task
        def read_catalog(self):
            nonlocal in_flight, peak_in_flight
            start_warmup.wait()
            if not self.operations:
                self.operations = list(OPERATIONS)
                self.rng.shuffle(self.operations)
            operation = self.operations.pop()
            upper = OPERATIONS[operation]
            values = {"entity_id": self.rng.randint(1, upper)} if upper else {}
            started = perf_counter()
            failure = None
            in_flight += 1
            if window and window[0] <= started < window[1]:
                peak_in_flight = max(peak_in_flight, in_flight)
            try:
                self.client.call(operation, **values)
            except Exception as error:
                failure = error
            finally:
                in_flight -= 1
            elapsed = (perf_counter() - started) * 1000
            events.request.fire(request_type=technology, name=operation, response_time=elapsed,
                                response_length=self.client.response_size, exception=failure,
                                context={"started": started})

    environment = Environment(user_classes=[CatalogUser], events=events,
                              stop_timeout=TIMEOUT_SECONDS + 5)
    runner = environment.create_local_runner()
    try:
        runner.start(users, spawn_rate=rate)
        deadline = perf_counter() + users / rate + 60
        while len(ready) < users and perf_counter() < deadline and not setup_errors:
            sleep(0.05)
        if len(ready) != users or setup_errors:
            raise RuntimeError(f"Clients initialized: {len(ready)}/{users}. {setup_errors[:3]}")
        start_warmup.set()
        sleep(warmup)
        start = perf_counter()
        window = (start, start + duration)
        sleep(duration)
    finally:
        start_warmup.set()
        runner.quit()

    if not samples:
        raise RuntimeError("No requests were measured")
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("operation", "latency_ms", "payload_bytes", "success", "error"))
        writer.writerows(samples)
    print(json.dumps({"requests": len(samples), "failures": sum(not row[3] for row in samples),
                      "peak_in_flight": peak_in_flight, "setup_barrier": True}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("technology")
    parser.add_argument("address")
    parser.add_argument("users", type=int)
    parser.add_argument("rate", type=float)
    parser.add_argument("warmup", type=float)
    parser.add_argument("duration", type=float)
    parser.add_argument("output", type=Path)
    parser.add_argument("repetition", type=int)
    run(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
