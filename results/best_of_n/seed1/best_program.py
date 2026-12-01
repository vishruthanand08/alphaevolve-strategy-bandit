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

  # Initialize honeycomb centers
  num_layers = 4
  center_radius = 0.3
  outer_radius = 0.7

  centers = []
  for layer in range(num_layers):
    for i in range(2 * layer + 1):
      angle = 2 * np.pi * i / (2 * layer + 1)
      x = 0.5 + (center_radius + (outer_radius - center_radius) * (layer / num_layers)) * np.cos(angle)
      y = 0.5 + (center_radius + (outer_radius - center_radius) * (layer / num_layers)) * np.sin(angle)
      centers.append([x, y])

  centers = np.array(centers)

  # Genetic algorithm parameters
  population_size = 100
  num_generations = 500
  mutation_rate = 0.01

  # Genetic algorithm setup
  def fitness_function(individual):
    centers = individual.reshape((28, 2))
    radii = compute_max_radii(centers)
    return np.sum(radii)

  def mutate(individual):
    individual += np.random.normal(0, mutation_rate, individual.shape)
    individual = np.clip(individual, 0.01, 0.99)
    return individual

  # Initialize population
  population = np.random.rand(population_size, 28 * 2)

  # Genetic algorithm loop
  for generation in range(num_generations):
    fitnesses = np.array([fitness_function(individual) for individual in population])
    best_individual = population[np.argmax(fitnesses)]
    population = np.random.rand(population_size, 28 * 2)
    population[0] = best_individual

  # Best individual is the solution
  centers = best_individual.reshape((28, 2))
  radii = compute_max_radii(centers)
  sum_radii = np.sum(radii)

  return centers, radii, sum_radii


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
