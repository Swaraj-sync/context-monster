from setuptools import find_packages, setup


setup(
    name="context-monster",
    version="0.1.0",
    description="A tiny pixel desktop monster that grows with your LLM context usage.",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Context Monster contributors",
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(include=["context_monster", "context_monster.*"]),
    include_package_data=True,
    package_data={"context_monster": ["models.json"]},
    entry_points={"console_scripts": ["context-monster=context_monster.cli:main"]},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: MacOS X",
        "Environment :: Win32 (MS Windows)",
        "Environment :: X11 Applications",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3 :: Only",
        "Topic :: Desktop Environment",
    ],
)

