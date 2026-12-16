"""Run python setup.py build_ext --inplace from backend/."""
from Cython.Build import cythonize
from setuptools import Extension, setup

setup(
    name="nova-accelerator",
    version="1.0.0",
    packages=[],
    ext_modules=cythonize(
        [Extension("app.services._commerce", ["app/services/commerce.py"])],
        compiler_directives={"language_level": "3"},
        build_dir="build/cython",
    ),
)
