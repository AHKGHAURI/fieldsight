"""Vercel entrypoint: Vercel's Python runtime finds `app` here (project root directory: backend).

rasterio's Linux wheel needs the system library libexpat.so.1, which Vercel's slim Python runtime lacks.
The build step in vercel.json copies it from Vercel's build machine into vendor_libs/; loading it here first
(RTLD_GLOBAL) lets rasterio's own libraries find it. Elsewhere vendor_libs/ doesn't exist and nothing happens.
"""
import ctypes
import glob
import os

for _lib in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor_libs", "*.so*"))):
    try:
        ctypes.CDLL(_lib, mode=ctypes.RTLD_GLOBAL)
    except OSError as exc:  # keep going: the import below reports anything still missing
        print(f"could not preload {_lib}: {exc}")

from app.main import app  # noqa: E402, F401
