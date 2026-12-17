Welcome to k4GeneratorsConfig's documentation!
=====================================


A python based module for the automatic generation of inputfiles for  Monte-Carlo(MC) generators.


- [Installation of the package](docs/install.md)
- [Running the package](docs/running.md)
- [Documentation of the yaml file structure](docs/config.md)
- [Command line options](docs/cmdline.md)
- [Running the automatic tests](docs/testing.md)
- [Keeping track of the detected issues](docs/found-issues.md)
- [Authors](docs/authors.md)

## Claude Code

The repository contains a skill for [Claude Code](https://claude.com/claude-code), `k4gen`, which sets up, checks, runs and compares event generation with this package from a request in plain words. In a clone of the repository it is available without installation. Elsewhere, install it as a plugin:
```
/plugin install k4gen --marketplace key4hep/k4GeneratorsConfig
```
The skill is in [claude/skills/k4gen](claude/skills/k4gen/SKILL.md).
