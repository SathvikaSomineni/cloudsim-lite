import unittest

from app import create_app
from app.config import Config


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(Config(repository="memory", sync_execution=True)).test_client()

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json(), {"status": "ok"})

    def test_create_and_fetch_job(self):
        res = self.client.post("/api/jobs", json={"duration_minutes": 20, "peak_load": 300})
        self.assertEqual(res.status_code, 202)
        job = res.get_json()
        self.assertEqual(job["status"], "COMPLETED")
        self.assertEqual(len(job["result"]["timeline"]), 20)

        fetched = self.client.get(f"/api/jobs/{job['id']}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.get_json()["id"], job["id"])

    def test_list_jobs_omits_timeline(self):
        self.client.post("/api/jobs", json={"duration_minutes": 5})
        jobs = self.client.get("/api/jobs").get_json()["jobs"]
        self.assertEqual(len(jobs), 1)
        self.assertNotIn("timeline", jobs[0]["result"])

    def test_validation_error_returns_400(self):
        res = self.client.post("/api/jobs", json={"min_instances": 0})
        self.assertEqual(res.status_code, 400)
        self.assertIn("min_instances", res.get_json()["error"])

    def test_unknown_job_returns_404(self):
        self.assertEqual(self.client.get("/api/jobs/does-not-exist").status_code, 404)

    def test_index_page_served(self):
        self.assertEqual(self.client.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
