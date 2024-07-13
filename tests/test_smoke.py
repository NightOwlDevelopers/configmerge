import subprocess, sys
def test_help():
    r = subprocess.run([sys.executable, "-m", "configmerge.cli", "--help"],
        capture_output=True, text=True,
        env={**__import__("os").environ, "PYTHONPATH": "merge_pkg"})
    assert r.returncode == 0
