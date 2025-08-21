"""
Setup script for the admin bot package.
"""
from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = fh.read().splitlines()

setup(
    name="admin-bot",
    version="1.0.0",
    author="Admin Bot Developer",
    author_email="example@example.com",
    description="A Telegram bot for managing free and VIP channels",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/adminfinal",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "adminbot=admin_bot.__main__:main",
        ],
    },
)