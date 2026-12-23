# soderer-pytools

Reusable Python utilities for terminal applications.

| Package | Content |
|---|---|
| `soderer_pytools.dialog` | Terminal dialogs for questions, option lists and file selection |
| `soderer_pytools.texttable` | Text tables with borders, alignment and colors |
| `soderer_pytools.utilities` | Menus, versions, colors, credentials store, crypto, SSH, Maven, Python packaging and general helpers |
| `soderer_pytools.connector` | GitHub, Git, Subversion, FTP, Nextcloud and Maven Central |

Needs Python 3.10 or higher.

## Installation and update

The same commands install the library and update it to the latest version:

```bash
python -m pip install --upgrade --no-deps --index-url https://soderer.de/python/ soderer-pytools
python -m pip install "soderer-pytools[all]"
```

The first command takes the library from soderer.de only. The second one adds the external libraries from PyPI and keeps the installed version of soderer-pytools. Do not use `--upgrade` in the second command, because pip would then search for soderer-pytools on PyPI, too.

The second command is only needed for these modules. Use a single extra instead of `all` to install fewer libraries:

| Extra | Needed for | Libraries |
|---|---|---|
| `crypto` | `CryptoUtilities` | cryptography |
| `ssh` | `SshUtilities`, `CredentialsStore` | paramiko, cryptography |
| `git` | `GitConnector_Local`, `VersionHistory` | GitPython |
| `github` | `GitHubConnector` | PyGithub |

## Usage

```python
from soderer_pytools.utilities.Version import Version

print(Version.getLatestVersionNumberText(["1.9.0", "1.10.0"]))
```

## Development

Use the sources of this project directly in another project, without building a wheel file:

```bash
python -m pip install -e "../soderer-pytools[all]"
```

## Release

Releases are created by BuildAndPublish:

1. Commit all changes and push them to GitHub
2. Execute `python BuildAndPublish.py -cmd QuickRelease soderer-pytools`

This creates the next version tag, builds the wheel file, attaches it to a new GitHub release and adds it to the index file on soderer.de.

The version is taken from the tag. The `version` in `pyproject.toml` is only used for local builds and does not need to be changed for a release.

To build a wheel file locally without a release, execute `python build_wheel.py`. It creates the file in `dist` and needs the module `build` (`python -m pip install build`).

## License

MIT, see [LICENSE.txt](LICENSE.txt)
