"""
setup.py
--------
Builds the C++ vol_engine extension module so Python can import it.

Usage (run from project root):
    pip install pybind11
    python setup.py build_ext --inplace

After this, you'll see a file like:
    vol_engine.cpython-311-x86_64-linux-gnu.so   (Linux/Mac)
    vol_engine.cp311-win_amd64.pyd                (Windows)

Then in Python:
    import vol_engine
    rv = vol_engine.RollingVol(window=20)
"""

from setuptools import setup, Extension
import pybind11
from pathlib import Path

ENGINE_DIR = Path("cpp_engine")

ext = Extension(
    name="vol_engine",
    sources=[
        str(ENGINE_DIR / "bindings.cpp"),
        str(ENGINE_DIR / "volatility.cpp"),
        str(ENGINE_DIR / "position_sizer.cpp"),
        str(ENGINE_DIR / "backtest_engine.cpp"),
    ],
    include_dirs=[
        pybind11.get_include(),
        str(ENGINE_DIR),
    ],
    language="c++",
    extra_compile_args=[
        "-std=c++20",
        "-O3",
        "-Wall",
    ] if __import__("sys").platform != "win32" else [
        "/std:c++20",
        "/O2",
    ],
)

setup(
    name="vol_engine",
    version="0.1.0",
    description="C++ volatility engine for vol-scaling strategy",
    ext_modules=[ext],
)
