from locust import HttpUser, task, between, events
import json
import random


class AlbusUser(HttpUser):
    """Simulated platform user for load testing."""

    wait_time = between(1, 5)

    def on_start(self):
        """Login before running tasks."""
        resp = self.client.post(
            "/auth/login",
            json={"email": "loadtest@test.com", "password": "Test123!"},
        )
        if resp.status_code == 200:
            self.token = resp.json().get("token", "")
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            self.token = None
            self.headers = {}

    @task(3)
    def health_check(self):
        self.client.get("/", name="health")

    @task(2)
    def list_assessments(self):
        if self.token:
            self.client.get("/assessments", headers=self.headers, name="list_assessments")

    @task(1)
    def start_exam(self):
        if self.token:
            self.client.post(
                "/exam/start",
                json={"assessment_id": "a1"},
                headers=self.headers,
                name="start_exam",
            )

    @task(1)
    def submit_exam(self):
        if self.token:
            answers = {f"q{i}": f"answer_{i}" for i in range(1, 6)}
            self.client.post(
                "/exam/submit",
                json={"session_id": "test-session", "answers": answers},
                headers=self.headers,
                name="submit_exam",
            )


@events.quitting.add_listener
def _(environment, **kw):
    if environment.stats.total.fail_ratio > 0.01:
        environment.process_exit_code = 1
