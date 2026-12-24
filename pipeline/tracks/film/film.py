"""Stands in for pipeline/stage/film.py when a stage is made without the film: land.py and mesh.py of pipeline/road find the generated stage under the names that they know."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "../../lib"), os.path.join(HERE, "../../road")]
import importlib
from core import Stage
R = Stage(importlib.import_module(os.environ.get("STAGE", "cropton"))); BUILD = SIM = os.path.join(os.environ["BUILD_DIR"], "road"); STAGE = os.environ.get("OUT", "."); RM = None; os.makedirs(BUILD, exist_ok=True)
