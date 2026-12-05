import unittest

from app.models import SimulationParams
from app.simulator import CloudSimulator


class SimulatorTests(unittest.TestCase):
    def test_same_seed_gives_same_result(self):
        p = SimulationParams(duration_minutes=30, seed=7)
        self.assertEqual(CloudSimulator(p).run(), CloudSimulator(p).run())

    def test_scales_out_under_load_and_respects_limits(self):
        p = SimulationParams(duration_minutes=60, base_load=50, peak_load=900,
                             min_instances=2, max_instances=6)
        result = CloudSimulator(p).run()
        counts = [t["instances"] for t in result["timeline"]]
        self.assertEqual(len(counts), 60)
        self.assertGreaterEqual(min(counts), 2)
        self.assertLessEqual(max(counts), 6)
        self.assertGreater(max(counts), counts[0])
        self.assertGreater(result["summary"]["scaling_events"], 0)

    def test_scale_in_is_gradual(self):
        sim = CloudSimulator(SimulationParams(min_instances=1, max_instances=10))
        self.assertEqual(sim.next_instance_count(current=8, demand=10), 7)

    def test_cost_matches_fleet_size(self):
        p = SimulationParams(duration_minutes=60, base_load=10, peak_load=10,
                             min_instances=2, max_instances=2, cost_per_instance_hour=0.10)
        self.assertAlmostEqual(CloudSimulator(p).run()["summary"]["total_cost_usd"], 0.2, places=3)


class ParamsTests(unittest.TestCase):
    def test_defaults_are_valid(self):
        SimulationParams.from_dict({})

    def test_rejects_bad_values(self):
        for bad in ({"min_instances": 0}, {"max_instances": 0}, {"duration_minutes": 0},
                    {"target_utilization": 1.5}, {"capacity_per_instance": 0}):
            with self.assertRaises(ValueError, msg=str(bad)):
                SimulationParams.from_dict(bad)

    def test_rejects_unknown_and_non_numeric(self):
        with self.assertRaises(ValueError):
            SimulationParams.from_dict({"nope": 1})
        with self.assertRaises(ValueError):
            SimulationParams.from_dict({"base_load": "abc"})


if __name__ == "__main__":
    unittest.main()
