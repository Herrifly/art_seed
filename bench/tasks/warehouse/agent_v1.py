"""The art_seed CLI with the bench-only `warehouse` skill added to the bundled catalog."""

import sys
from pathlib import Path

from art_seed import factory
from art_seed.cli import main
from art_seed.skills.loader import CATALOG_DIR, load_skills

SKILLS = Path(__file__).parent / "skills"
factory.load_skills = lambda *_: load_skills(CATALOG_DIR, SKILLS)
sys.exit(main())
