import sys

from Cython.Build import cythonize
from setuptools import Extension, setup

extra = [] if sys.platform == "win32" else ["-O3"]

setup(
    ext_modules=cythonize(
        [
            Extension(
                "fastprefix._fastprefix",
                ["src/fastprefix/_fastprefix.pyx"],
                extra_compile_args=extra,
            )
        ],
        compiler_directives={"language_level": "3"},
    ),
)
