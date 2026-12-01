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
  # First, place a large circle in the center
  centers[0] = [0.5, 0.5]

  # Place circles in a more random but structured manner
  for i in range(8):
    angle = 2 * np.pi * i / 8
    radius = 0.3 * (1 + 0.2 * np.random.rand())
    centers[i + 1] = [0.5 + radius * np.cos(angle), 0.5 + radius * np.sin(angle)]

  for i in range(16):
    angle = 2 * np.pi * i / 16
    radius = 0.7 * (1 + 0.2 * np.random.rand())
    centers[i + 9] = [0.5 + radius * np.cos(angle), 0.5 + radius * np.sin(angle)]

  # Ensure all circles are within the unit square
  centers = np.clip(centers, 0.01, 0.99)

  # Additional positioning adjustment to make sure all circles
  # are inside the square and don't overlap
  # Clip to ensure everything is inside the unit square
  centers = np.clip(centers, 0.01, 0.99)

  # Perform Simulated Annealing with an aggressive cooling schedule
  centers, radii, sum_radii = simulated_annealing(centers, cooling_rate=0.99, num_iterations=10000)

  return centers, radii, sum_radii


def simulated_annealing(centers, cooling_rate=0.95, num_iterations=1000):
  """Perform Simulated Annealing to find the optimal circle packing arrangement."""
  n = centers.shape[0]
  current_centers = centers.copy()
  current_radii = compute_max_radii(current_centers)
  current_sum_radii = np.sum(current_radii)

  temperature = 1.0

  for iteration in range(num_iterations):
    # Generate a new solution by slightly perturbing the current centers
    new_centers = current_centers + np.random.normal(0, 0.005, (n, 2))
    new_centers = np.clip(new_centers, 0.01, 0.99)
    new_radii = compute_max_radii(new_centers)
    new_sum_radii = np.sum(new_radii)

    # Calculate the change in the sum of radii
    delta_sum_radii = new_sum_radii - current_sum_radii

    # Accept the new solution if it improves the sum of radii or with a certain probability otherwise
    if delta_sum_radii > 0 or np.random.rand() < np.exp(delta_sum_radii / temperature):
      current_centers = new_centers
      current_radii = new_radii
      current_sum_radii = new_sum_radii

    # Cool down the temperature
    temperature *= cooling_rate

  return current_centers, current_radii, current_sum_radii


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
