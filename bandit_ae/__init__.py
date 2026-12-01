"""Strategy-bandit extension of DeepMind's minimal AlphaEvolve.

Importing this package puts the official implementation
(third_party/deepmind_alphaevolve/src) on sys.path so that its `components`
package can be imported unmodified.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFFICIAL_SRC = os.path.join(ROOT, "third_party", "deepmind_alphaevolve", "src")
if OFFICIAL_SRC not in sys.path:
    sys.path.insert(0, OFFICIAL_SRC)
