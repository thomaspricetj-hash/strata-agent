from setuptools import setup, find_packages

setup(
    name="strata_agent",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[],
    entry_points={
        "console_scripts": [
            "strata-agent=strata_agent.cli:main"
        ]
    }
)
