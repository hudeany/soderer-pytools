"""
Builds the wheel file of this project in directory "dist".
Needs the Python module "build": python -m pip install build
"""
import importlib.util
import shutil
import subprocess
import sys

from pathlib import Path

PROJECT_DIRECTORY = Path(__file__).resolve().parent

def main():
	# The project directory itself is ignored here, because its directory "build" could be mistaken for the module
	sys.path = [path for path in sys.path if Path(path or ".").resolve() != PROJECT_DIRECTORY]
	if importlib.util.find_spec("build") is None:
		sys.exit("Missing Python module 'build'. Install it by: \"" + sys.executable + "\" -m pip install build")

	# Old build results are removed, because setuptools would pack already deleted modules again
	for directoryName in ["build", "dist"]:
		shutil.rmtree(PROJECT_DIRECTORY / directoryName, ignore_errors=True)

	# Executed in the source directory, so "-m build" does not find the directory "build" instead of the module
	result = subprocess.run([sys.executable, "-m", "build", "--wheel", "--outdir", str(PROJECT_DIRECTORY / "dist"), str(PROJECT_DIRECTORY)], cwd=PROJECT_DIRECTORY / "src")
	if result.returncode != 0:
		sys.exit(result.returncode)

	for wheelFilePath in (PROJECT_DIRECTORY / "dist").glob("*.whl"):
		print("Created wheel file: " + str(wheelFilePath))

if __name__ == "__main__":
	main()
