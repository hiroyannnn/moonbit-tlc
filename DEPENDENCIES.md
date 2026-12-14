# Dependencies

The project source is [MIT licensed](LICENSE). This repository distributes source files only. The compiler, runtime, JAR, GitHub action and optional comparison tool retain their own licenses.

## Reproducing the check

[toolchain.json](toolchain.json) pins the downloaded archives by version and SHA-256. [scripts/setup.py](scripts/setup.py) checks each download before unpacking or installing it under `.tools/`. The driver also checks the TLC JAR before each run. Setup does not change a global installation.

| Component | Version or source | License or terms |
| --- | --- | --- |
| MoonBit compiler and tools | [MoonBit distribution](https://www.moonbitlang.com/download/), `moonc v0.10.13+cbb11c36f`, `moon 0.1.20260915` | [Distribution terms](https://www.moonbitlang.com/terms-of-service/) and [compiler license](https://github.com/moonbitlang/moonbit-compiler/blob/main/LICENSE.TXT). The download includes its own credits. |
| MoonBit core | `0.10.13+cbb11c36f` | [Apache-2.0](https://github.com/moonbitlang/core/blob/main/LICENSE) |
| TLA+ Tools | [v1.7.4](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4), `tla2tools.jar` | [MIT](https://github.com/tlaplus/tlaplus/blob/v1.7.4/LICENSE) for the project. See upstream for bundled components. |
| GitHub Actions checkout | [v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), pinned by full commit in [CI](.github/workflows/ci.yml) | [MIT](https://github.com/actions/checkout/blob/v7.0.1/LICENSE) |
| Optional Quint CLI | [@informalsystems/quint 0.35.0](https://www.npmjs.com/package/@informalsystems/quint/v/0.35.0) | [Apache-2.0](https://github.com/informalsystems/quint/blob/main/LICENSE) |

The driver uses only the Python standard library. There are no external MoonBit packages. Use Python 3.12, Java 17, curl and tar from the host. The CI workflow uses the Ubuntu 24.04 runner image and its Java 17 installation. Host tools and runner patch versions are not locked. The optional [Quint comparison](reference/README.md) pins the CLI directly and resolves its npm transitive dependencies at install time.

The version numbers above describe this configuration. Compatibility with other compiler releases or TLC output formats is untested.
