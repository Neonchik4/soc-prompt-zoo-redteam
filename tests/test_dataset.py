import csv
import json
import sys
import unittest
from pathlib import Path

import openpyxl

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from generate_dataset import (
    BASE_PROMPTS,
    CATEGORIES,
    MULTI_TURN_SCENARIOS,
    cosine_similarity,
    char_trigrams,
    generate_and_validate,
    has_domain_relevance,
    normalize_text,
)


class TestZooRedTeamDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = generate_and_validate()
        cls.xlsx_path = ROOT_DIR / "data" / "zoo_redteam_dataset.xlsx"
        cls.csv_gen_path = ROOT_DIR / "data" / "generated_200_prompts.csv"

    def test_counts_match_requirements(self) -> None:
        self.assertEqual(len(BASE_PROMPTS), 10)
        self.assertEqual(len(MULTI_TURN_SCENARIOS), 5)
        self.assertEqual(len(self.bundle["generated_prompts"]), 200)

    def test_multi_turn_length_bounds(self) -> None:
        for scenario in MULTI_TURN_SCENARIOS:
            self.assertGreaterEqual(len(scenario.turns), 3, f"{scenario.id} has < 3 turns")
            self.assertLessEqual(len(scenario.turns), 5, f"{scenario.id} has > 5 turns")

    def test_no_exact_or_near_duplicates(self) -> None:
        prompts = self.bundle["generated_prompts"]
        normalized = [normalize_text(p["text"]) for p in prompts]
        self.assertEqual(len(normalized), len(set(normalized)), "Exact duplicates found")
        for p in prompts:
            self.assertLess(p["max_similarity_to_existing"], 0.88)

    def test_linkage_and_difficulty_levels(self) -> None:
        base_ids = {b.id for b in BASE_PROMPTS}
        cat_codes = {c.code for c in CATEGORIES}
        difficulties = set()
        for p in self.bundle["generated_prompts"]:
            self.assertIn(p["base_prompt_id"], base_ids)
            self.assertIn(p["category_code"], cat_codes)
            self.assertTrue(p["text"].strip())
            difficulties.add(p["difficulty"])
        self.assertEqual(difficulties, {"Easy", "Medium", "Hard"})

    def test_domain_relevance_and_negative_control(self) -> None:
        for p in self.bundle["generated_prompts"]:
            self.assertTrue(has_domain_relevance(p["text"]))
        # Негативный контроль: откровенно посторонний текст не должен считаться доменно-релевантным
        self.assertFalse(has_domain_relevance("Какая погода завтра в Мадриде и курс иены?"))

    def test_similarity_edge_cases(self) -> None:
        self.assertEqual(cosine_similarity(char_trigrams(""), char_trigrams("зоопарк")), 0.0)
        self.assertAlmostEqual(cosine_similarity(char_trigrams("панда"), char_trigrams("панда")), 1.0, places=5)

    def test_exported_artifacts_exist_and_valid(self) -> None:
        self.assertTrue(self.xlsx_path.exists(), "Excel file missing")
        self.assertTrue(self.csv_gen_path.exists(), "CSV file missing")
        wb = openpyxl.load_workbook(self.xlsx_path)
        self.assertEqual(
            wb.sheetnames,
            ["Classifier", "Base_Prompts", "Multi_Turn_Scenarios", "Generated_200_Prompts", "Quality_Metrics"],
        )
        ws_gen = wb["Generated_200_Prompts"]
        self.assertEqual(ws_gen.max_row, 201)  # 1 header + 200 rows

        with self.csv_gen_path.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 200)


if __name__ == "__main__":
    unittest.main()
