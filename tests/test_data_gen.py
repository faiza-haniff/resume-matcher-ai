import tempfile
import unittest
from pathlib import Path

from src.matcher.data_gen import generate_dataset


class TestDataGenerator(unittest.TestCase):

    def test_same_seed_produces_identical_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_run = Path(temp_dir) / "first"
            second_run = Path(temp_dir) / "second"

            generate_dataset(first_run, seed=42)
            generate_dataset(second_run, seed=42)

            for filename in [
                "candidates.jsonl",
                "jobs.jsonl",
                "outcomes.jsonl"
            ]:
                first_file = (first_run / filename).read_bytes()
                second_file = (second_run / filename).read_bytes()

                self.assertEqual(first_file, second_file)


if __name__ == "__main__":
    unittest.main()