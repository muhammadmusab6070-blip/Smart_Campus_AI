import unittest

from ann.feature_encoder import FEATURE_ORDER, encode_request, normalize_features
from ann.priority_model import (
    PRIORITY_LABELS,
    predict_priority,
    train_and_evaluate_models,
)


class TestANNModule(unittest.TestCase):
    """Tests covering feature encoding, model training, output contract, and errors."""

    def test_feature_order_and_encoding_example(self):
        """Ensure encode_request matches the PDF example x = [0, 0, 8, 9, 5, 4, 1]."""
        self.assertEqual(
            FEATURE_ORDER,
            [
                "Role",
                "RequestType",
                "Severity",
                "TimeSensitivity",
                "CrowdLevel",
                "Distance",
                "Eligibility",
            ],
        )
        sample = {
            "role": "student",
            "request_type": "Full_Service_Request",
            "category": "AI_Lab_Support",
            "severity": 8,
            "time_sensitivity": 9,
            "crowd_level": 5,
            "distance": 4,
            "eligibility": True,
        }
        vector = encode_request(sample)
        self.assertEqual(vector, [0.0, 0.0, 8.0, 9.0, 5.0, 4.0, 1.0])
        normalized = normalize_features(vector)
        self.assertTrue((normalized >= 0.0).all() and (normalized <= 1.0).all())

    def test_model_training_and_reproducibility(self):
        """Ensure Perceptron and MLP train cleanly with reproducible accuracy."""
        _, _, metrics_run1 = train_and_evaluate_models()
        _, _, metrics_run2 = train_and_evaluate_models()
        self.assertEqual(metrics_run1, metrics_run2)
        self.assertGreaterEqual(metrics_run1["mlp_test_accuracy"], 0.80)
        self.assertGreaterEqual(metrics_run1["perceptron_test_accuracy"], 0.80)

    def test_predict_priority_contract_urgent_and_low(self):
        """Verify predict_priority returns valid contract keys and sensible labels."""
        urgent_req = {
            "role": "student",
            "request_type": "Full_Service_Request",
            "category": "Emergency_Help",
            "severity": 10,
            "time_sensitivity": 10,
            "crowd_level": 9,
            "distance": 5,
            "eligibility_claim": True,
        }
        urgent_out = predict_priority(urgent_req)
        self.assertEqual(set(urgent_out.keys()), {"binary_priority", "final_priority", "confidence"})
        self.assertEqual(urgent_out["binary_priority"], "urgent")
        self.assertIn(urgent_out["final_priority"], PRIORITY_LABELS)
        self.assertEqual(urgent_out["final_priority"], "urgent")
        self.assertGreater(urgent_out["confidence"], 0.5)

        low_req = {
            "role": "student",
            "request_type": "Booking_or_Scheduling",
            "category": "Access_Request",
            "severity": 1,
            "time_sensitivity": 2,
            "crowd_level": 1,
            "distance": 2,
            "eligibility_claim": True,
        }
        low_out = predict_priority(low_req)
        self.assertEqual(low_out["binary_priority"], "not_urgent")
        self.assertEqual(low_out["final_priority"], "low")

    def test_invalid_inputs_raise_value_error(self):
        """Ensure invalid role, category, or out-of-range severity raise ValueError."""
        with self.assertRaises(ValueError):
            encode_request(
                {
                    "role": "visitor",
                    "category": "AI_Lab_Support",
                    "severity": 5,
                    "time_sensitivity": 5,
                    "crowd_level": 5,
                }
            )
        with self.assertRaises(ValueError):
            encode_request(
                {
                    "role": "student",
                    "category": "AI_Lab_Support",
                    "severity": 15,
                    "time_sensitivity": 5,
                    "crowd_level": 5,
                }
            )


if __name__ == "__main__":
    unittest.main()