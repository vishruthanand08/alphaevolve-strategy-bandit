# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ==============================================================================

# EVOLVE-BLOCK-START
"""Constructor-based circle packing for n=28 circles."""
import numpy as np


def construct_packing(n):
  """Construct a specific arrangement of 28 circles in a unit square.

  The goal is to maximize the sum of their radii.

  Args:
      n: Number of circles.

  Returns:
      Tuple of (centers, radii, sum_of_radii)
      centers: np.array of shape (28, 2) with (x, y) coordinates
      radii: np.array of shape (28) with radius of each circle
      sum_of_radii: Sum of all radii
  """
  # Initialize arrays for 28 circles
  centers = np.zeros((n, 2))

  # Place circles in a structured pattern
  # This is a simple pattern - evolution will improve this

  # First, place a large circle in the center
  centers[0] = [0.5, 0.5]

  # Place 8 circles around it in a ring
  for i in range(8):
    angle = 2 * np.pi * i / 8
    centers[i + 1] = [0.5 + 0.3 * np.cos(angle), 0.5 + 0.3 * np.sin(angle)]

  # Place 16 more circles in an outer ring
  for i in range(16):
    angle = 2 * np.pi * i / 16
    centers[i + 9] = [0.5 + 0.7 * np.cos(angle), 0.5 + 0.7 * np.sin(angle)]

  # Simulated Annealing parameters
  initial_temperature = 1.0
  final_temperature = 1e-5
  cooling_rate = 0.99
  max_iterations = 10000

  # Simulated Annealing
  current_centers = centers.copy()
  current_radii = compute_max_radii(current_centers)
  current_sum_radii = np.sum(current_radii)

  best_centers = current_centers.copy()
  best_radii = current_radii.copy()
  best_sum_radii = current_sum_radii

  temperature = initial_temperature

  for _ in range(max_iterations):
    # Generate a new candidate configuration
    new_centers = current_centers.copy()
    for i in range(n):
      new_centers[i] += np.random.uniform(-0.01, 0.01, 2)
    new_centers = np.clip(new_centers, 0.01, 0.99)

    new_radii = compute_max_radii(new_centers)
    new_sum_radii = np.sum(new_radii)

    # Calculate the difference in sum of radii
    delta_sum_radii = new_sum_radii - current_sum_radii

    # Accept the new configuration if it improves the sum of radii
    # or with a certain probability if it doesn't
    if delta_sum_radii > 0 or np.random.rand() < np.exp(delta_sum_radii / temperature):
      current_centers = new_centers
      current_radii = new_radii
      current_sum_radii = new_sum_radii

      # Update the best configuration if the new one is better
      if current_sum_radii > best_sum_radii:
        best_centers = current_centers.copy()
        best_radii = current_radii.copy()
        best_sum_radii = current_sum_radii

    # Cool down the temperature
    temperature *= cooling_rate

  return best_centers, best_radii, best_sum_radii


def compute_max_radii(centers):
  """Compute the maximum possible radii for each circle position.

  Make sure that they don't overlap and stay within the unit square.

  Args:
      centers: np.array of shape (n, 2) with (x, y) coordinates

  Returns:
      np.array of shape (n) with radius of each circle
  """
  n = centers.shape[0]
  radii = np.ones(n)

  # First, limit by distance to square borders
  for i in range(n):
    x, y = centers[i]
    # Distance to borders
    radii[i] = min(x, y, 1 - x, 1 - y)

  # Then, limit by distance to other circles
  # Each pair of circles with centers at distance d can have
  # sum of radii at most d to avoid overlap
  for i in range(n):
    for j in range(i + 1, n):
      dist = np.sqrt(np.sum((centers[i] - centers[j]) ** 2))

      # If current radii would cause overlap
      if radii[i] + radii[j] > dist:
        # Scale both radii proportionally
        scale = dist / (radii[i] + radii[j] + 1e-7)
        radii[i] *= scale
        radii[j] *= scale

  return radii
# EVOLVE-BLOCK-END


def _circles_overlap(centers, radii):
  """Protected function to compute max radii."""
  n = centers.shape[0]

  for i in range(n):
    for j in range(i + 1, n):
      dist = np.sqrt(np.sum((centers[i] - centers[j]) ** 2))
      if radii[i] + radii[j] > dist:
        return True

  return False


def evaluate(n: int = 28) -> dict[str, float]:
  """Construct a packing and evaluate its score."""
  centers, radii, _ = construct_packing(n)
  if (
      centers.shape != (n, 2)
      or not np.isfinite(centers).all()
      or not (
          (radii[:, None] <= centers) & (centers <= 1 - radii[:, None])
      ).all()
  ):
    return {'scores_to_maximize': {'sum_of_radii': -np.inf}}

  if (
      radii.shape != (n,)
      or not np.isfinite(radii).all()
      or not (0 <= radii).all()
  ):
    return {'scores_to_maximize': {'sum_of_radii': -np.inf}}

  if _circles_overlap(centers, radii):
    return {'scores_to_maximize': {'sum_of_radii': -np.inf}}

  return {'scores_to_maximize': {'sum_of_radii': float(np.sum(radii))}}
