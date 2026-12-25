"""Builds every example of the model kit inside eryx, so a wheel or a kit change that only works natively fails here.

python wheels/check.py SITE   # SITE holds the unpacked wheels, trimesh, networkx, strata-python, modelkit and threedee
"""

import shutil
import sys
import tempfile
from pathlib import Path

import eryx  # ty: ignore[unresolved-import]  # pyeryx, installed for this check only

KIT = Path(__file__).resolve().parent.parent
BUILD = """
from pathlib import Path
from modelkit.__main__ import run
report = run(Path('/work/model.py'), Path('/work/out'))
print(report['ok'], report.get('problems'), report.get('failed_tests'))
"""


def main(site: str) -> int:
    # trimesh is left out of the pre-imports: modelkit must stand in for bz2 before networkx is imported
    factory = eryx.SandboxFactory(site_packages=site, imports=["numpy", "manifold3d", "fcl", "PIL.Image"])
    failed = 0
    for example in sorted((KIT / "modelkit/examples").glob("*.py")):
        with tempfile.TemporaryDirectory() as work:
            shutil.copy(example, Path(work) / "model.py")
            limits = eryx.ResourceLimits(execution_timeout_ms=600_000, max_memory_bytes=2 << 30)
            sandbox = factory.create_sandbox(volumes=[(work, "/work", False)], resource_limits=limits)
            result = sandbox.execute(BUILD)
            said = result.stdout.decode().strip() if isinstance(result.stdout, bytes) else result.stdout.strip()
            print(example.name, f"{result.duration_ms / 1000:.0f}s", said[:1500])
            failed += not (said.startswith("True") and (Path(work) / "out/model.glb").is_file())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
