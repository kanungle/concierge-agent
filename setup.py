"""
Setup script for concierge-agent package.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="concierge-agent",
    version="0.1.0",
    author="Neil Kanungo",
    author_email="neil.kanungo@gmail.com",
    description="Multi-tenant concierge agent with personalized memory using Qdrant and LlamaIndex",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/kanungle/concierge-agent",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
)
