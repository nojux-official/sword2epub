#!/usr/bin/env python

import setuptools

setuptools.setup(
    name='sword2epub',
    version='0.1.0',
    description='Convert SWORD Bible modules to ePub format',
    author='',
    packages=setuptools.find_packages('src'),
    package_dir={"": "src"},
    include_package_data=True,
    install_requires=[
        'beautifulsoup4>=4.9.0',
        'lxml>=4.6.0',
        'Jinja2>=3.0.0',
        'pysword>=0.2.7',
        'ebooklib>=0.18',
    ],
    entry_points={
        'console_scripts': [
            'sword2epub=sword2epub.main:main',
        ],
    },
    python_requires='>=3.8',
    zip_safe=False,
)
