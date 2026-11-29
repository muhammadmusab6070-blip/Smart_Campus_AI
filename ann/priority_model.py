
# ANN priority prediction using Perceptron and MLP models.

import csv
from pathlib import Path

import numpy as np

from ann.feature_encoder import (
    FEATURE_ORDER,
    ROLE_ENCODING,
    REQUEST_TYPE_ENCODING,
    encode_request,
    normalize_features,
)

# Reproducible random seed
RANDOM_SEED = 42

# Model output labels
BINARY_LABELS = {0: "not_urgent", 1: "urgent"}
PRIORITY_LABELS = ["low", "normal", "high", "urgent"]

# Default dataset path
DATASET_PATH = Path(__file__).resolve().parent / "dataset.csv"

# Cache trained models
_CACHED_MODELS = None


class PerceptronModel:
    # Binary Perceptron classifier.

    def __init__(self, input_size=7, learning_rate=0.05, epochs=100):
        # Initialize weights and training settings.
        self.input_size = input_size
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.weights = np.zeros(input_size, dtype=float)
        self.bias = 0.0

    def _step_activation(self, linear_output):
        # Apply binary step activation.
        return np.where(linear_output >= 0.0, 1, 0)

    def fit(self, features, labels):
        # Train the Perceptron.
        features_array = np.asarray(features, dtype=float)
        labels_array = np.asarray(labels, dtype=int)

        rng = np.random.default_rng(RANDOM_SEED)
        self.weights = rng.normal(0.0, 0.01, size=self.input_size)
        self.bias = 0.0

        for _ in range(self.epochs):
            for sample_x, target_y in zip(features_array, labels_array):
                linear_sum = float(np.dot(sample_x, self.weights) + self.bias)
                predicted_y = 1 if linear_sum >= 0.0 else 0
                error = target_y - predicted_y
                if error != 0:
                    self.weights += self.learning_rate * error * sample_x
                    self.bias += self.learning_rate * error

    def predict(self, features):
        # Predict binary labels.
        features_array = np.asarray(features, dtype=float)
        linear_output = np.dot(features_array, self.weights) + self.bias
        return self._step_activation(linear_output)

    def evaluate(self, features, labels):
        # Calculate classification accuracy.
        predictions = self.predict(features)
        labels_array = np.asarray(labels, dtype=int)
        return float(np.mean(predictions == labels_array))


class MLPModel:
    # Multiclass neural network classifier.

    def __init__(
        self,
        input_size=7,
        hidden1_size=4,
        hidden2_size=3,
        output_size=4,
        learning_rate=0.15,
        epochs=2000,
    ):
        # Initialize network layers and weights.
        self.input_size = input_size
        self.hidden1_size = hidden1_size
        self.hidden2_size = hidden2_size
        self.output_size = output_size
        self.learning_rate = learning_rate
        self.epochs = epochs

        rng = np.random.default_rng(RANDOM_SEED)
        self.weights1 = rng.normal(
            0.0, np.sqrt(1.0 / input_size), size=(input_size, hidden1_size)
        )
        self.bias1 = np.zeros((1, hidden1_size), dtype=float)

        self.weights2 = rng.normal(
            0.0, np.sqrt(1.0 / hidden1_size), size=(hidden1_size, hidden2_size)
        )
        self.bias2 = np.zeros((1, hidden2_size), dtype=float)

        self.weights3 = rng.normal(
            0.0, np.sqrt(1.0 / hidden2_size), size=(hidden2_size, output_size)
        )
        self.bias3 = np.zeros((1, output_size), dtype=float)

    def _softmax(self, logits):
        # Convert scores into probabilities.
        shifted_logits = logits - np.max(logits, axis=1, keepdims=True)
        exponentials = np.exp(shifted_logits)
        return exponentials / np.sum(exponentials, axis=1, keepdims=True)

    def _forward(self, features):
        # Perform forward propagation.
        z1 = np.dot(features, self.weights1) + self.bias1
        a1 = np.tanh(z1)

        z2 = np.dot(a1, self.weights2) + self.bias2
        a2 = np.tanh(z2)

        z3 = np.dot(a2, self.weights3) + self.bias3
        probabilities = self._softmax(z3)
        return a1, a2, probabilities

    def fit(self, features, class_indices):
        # Train the MLP using backpropagation.
        features_array = np.asarray(features, dtype=float)
        labels_array = np.asarray(class_indices, dtype=int)
        sample_count = features_array.shape[0]

        # Create one-hot target labels
        one_hot_targets = np.zeros((sample_count, self.output_size), dtype=float)
        one_hot_targets[np.arange(sample_count), labels_array] = 1.0

        for _ in range(self.epochs):
            # Forward propagation
            a1, a2, probabilities = self._forward(features_array)

            # Calculate output layer gradients
            dz3 = (probabilities - one_hot_targets) / sample_count
            dw3 = np.dot(a2.T, dz3)
            db3 = np.sum(dz3, axis=0, keepdims=True)

            # Calculate hidden layer 2 gradients
            da2 = np.dot(dz3, self.weights3.T)
            dz2 = da2 * (1.0 - a2 ** 2)
            dw2 = np.dot(a1.T, dz2)
            db2 = np.sum(dz2, axis=0, keepdims=True)

            # Calculate hidden layer 1 gradients
            da1 = np.dot(dz2, self.weights2.T)
            dz1 = da1 * (1.0 - a1 ** 2)
            dw1 = np.dot(features_array.T, dz1)
            db1 = np.sum(dz1, axis=0, keepdims=True)

            # Update weights and biases
            self.weights3 -= self.learning_rate * dw3
            self.bias3 -= self.learning_rate * db3
            self.weights2 -= self.learning_rate * dw2
            self.bias2 -= self.learning_rate * db2
            self.weights1 -= self.learning_rate * dw1
            self.bias1 -= self.learning_rate * db1

    def predict_proba(self, features):
        # Return class probabilities.
        features_array = np.asarray(features, dtype=float)
        if features_array.ndim == 1:
            features_array = features_array.reshape(1, -1)
        _, _, probabilities = self._forward(features_array)
        return probabilities

    def predict(self, features):
        # Predict class indices.
        probabilities = self.predict_proba(features)
        return np.argmax(probabilities, axis=1)

    def evaluate(self, features, class_indices):
        # Calculate classification accuracy.
        predictions = self.predict(features)
        labels_array = np.asarray(class_indices, dtype=int)
        return float(np.mean(predictions == labels_array))


def load_dataset(csv_path=DATASET_PATH):
    # Load and encode the training dataset.
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"ANN dataset file not found at: {path}")

    raw_rows = []
    binary_targets = []
    multiclass_targets = []

    with path.open("r", encoding="utf-8", newline="") as file_handle:
        reader = csv.DictReader(file_handle)
        for row_number, row in enumerate(reader, start=2):
            try:
                role_code = ROLE_ENCODING[row["role"].strip()]
                type_code = REQUEST_TYPE_ENCODING[row["request_type"].strip()]
                feature_row = [
                    float(role_code),
                    float(type_code),
                    float(row["severity"]),
                    float(row["time_sensitivity"]),
                    float(row["crowd_level"]),
                    float(row["distance"]),
                    float(row["eligibility"]),
                ]
                binary_label = int(row["binary_label"])
                priority_index = PRIORITY_LABELS.index(row["priority_label"].strip().lower())
            except (KeyError, ValueError) as exc:
                raise ValueError(
                    f"Invalid dataset entry on row {row_number}: {exc}"
                ) from exc

            raw_rows.append(feature_row)
            binary_targets.append(binary_label)
            multiclass_targets.append(priority_index)

    if not raw_rows:
        raise ValueError("ANN dataset CSV is empty.")

    normalized_x = normalize_features(raw_rows)
    return (
        normalized_x,
        np.asarray(binary_targets, dtype=int),
        np.asarray(multiclass_targets, dtype=int),
    )


def train_and_evaluate_models(csv_path=DATASET_PATH):
    # Train and evaluate both models.
    features, binary_y, multiclass_y = load_dataset(csv_path)

    # Shuffle data and split into training and testing sets
    rng = np.random.default_rng(RANDOM_SEED)
    indices = np.arange(len(features))
    rng.shuffle(indices)

    split_index = int(len(indices) * 0.8)
    train_idx = indices[:split_index]
    test_idx = indices[split_index:]

    x_train, x_test = features[train_idx], features[test_idx]
    bin_train, bin_test = binary_y[train_idx], binary_y[test_idx]
    multi_train, multi_test = multiclass_y[train_idx], multiclass_y[test_idx]

    perceptron = PerceptronModel(input_size=len(FEATURE_ORDER))
    perceptron.fit(x_train, bin_train)

    mlp = MLPModel(input_size=len(FEATURE_ORDER))
    mlp.fit(x_train, multi_train)

    metrics = {
        "total_samples": len(features),
        "train_samples": len(train_idx),
        "test_class_counts": {label: int(np.sum(multi_test == i)) for i, label in enumerate(PRIORITY_LABELS)},
        "test_samples": len(test_idx),
        "perceptron_train_accuracy": round(perceptron.evaluate(x_train, bin_train), 4),
        "perceptron_test_accuracy": round(perceptron.evaluate(x_test, bin_test), 4),
        "mlp_train_accuracy": round(mlp.evaluate(x_train, multi_train), 4),
        "mlp_test_accuracy": round(mlp.evaluate(x_test, multi_test), 4),
    }
    return perceptron, mlp, metrics


def _get_trained_models():
    # Train models once and reuse them.
    global _CACHED_MODELS
    if _CACHED_MODELS is None:
        perceptron, mlp, _ = train_and_evaluate_models()
        _CACHED_MODELS = (perceptron, mlp)
    return _CACHED_MODELS


def predict_priority(request):
    # Predict request priority and confidence.
    raw_vector = encode_request(request)
    normalized_vector = normalize_features(raw_vector).reshape(1, -1)

    perceptron, mlp = _get_trained_models()

    binary_class = int(perceptron.predict(normalized_vector)[0])
    binary_label = BINARY_LABELS[binary_class]

    probabilities = mlp.predict_proba(normalized_vector)[0]
    predicted_index = int(np.argmax(probabilities))
    final_label = PRIORITY_LABELS[predicted_index]
    confidence = round(float(probabilities[predicted_index]), 2)

    return {
        "binary_priority": binary_label,
        "final_priority": final_label,
        "confidence": confidence,
    }


if __name__ == "__main__":
    # Run model evaluation and sample prediction.
    _, _, evaluation = train_and_evaluate_models()
    print("=== ANN Model Evaluation (Perceptron vs MLP) ===")
    for metric_name, metric_value in evaluation.items():
        print(f"  {metric_name}: {metric_value}")

    sample_request = {
        "request_id": "REQ205",
        "name": "Ali",
        "role": "student",
        "request_type": "Full_Service_Request",
        "category": "AI_Lab_Support",
        "current_location": "Hostel",
        "preferred_slot": 2,
        "severity": 8,
        "time_sensitivity": 9,
        "crowd_level": 5,
        "distance": 4,
        "eligibility_claim": True,
    }
    print("\n=== Sample Prediction ===")
    print("Input:", sample_request)
    print("Output:", predict_priority(sample_request))
