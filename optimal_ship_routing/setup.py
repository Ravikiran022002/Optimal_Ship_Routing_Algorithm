from setuptools import setup, find_packages

setup(
    name="optimal_ship_routing",
    version="0.1",
    packages=find_packages(),
    install_requires=[
        "numpy",
        "pandas",
        "scipy",
        "matplotlib",
        "folium",
        "requests",
        "pyyaml",
    ],
    entry_points={
        "console_scripts": [
            "optimal_ship_routing=main:main",
        ],
    },
)