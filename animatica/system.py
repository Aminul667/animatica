"""Everything that depends on the operating system, in one place (runs in normal Python, not Blender).

animatica supports Windows for now. Mac and Linux need their own branch in each function below;
nothing else in the package should look at the operating system.
"""
import glob
import os
import shutil
import sys

WINDOWS = sys.platform == "win32"


def config_path():
    """Where `animatica --set-blender` remembers its settings."""
    base = os.environ.get("APPDATA") if WINDOWS else None
    return os.path.join(base or os.path.expanduser("~"), "animatica", "config.json")


def blender_candidates():
    """Installed blender executables found in the usual places (the newest is chosen from these)."""
    found = []
    if WINDOWS:
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")):
            if base:
                found += glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe"))
    on_path = shutil.which("blender")
    if on_path:
        found.append(on_path)
    return found


def open_file(path):
    """Show a finished render in the system's default app (the -p flag)."""
    if WINDOWS:
        os.startfile(path)
    else:
        import subprocess
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])


def cuda_libraries():
    """Make the CUDA libraries from the nvidia-* pip packages loadable (`animatica timings` on a GPU).
    Windows does not search their folders by itself."""
    try:
        import nvidia
    except ImportError:
        return
    for root in nvidia.__path__:
        for d in glob.glob(os.path.join(root, "*", "bin")):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                os.add_dll_directory(d)
