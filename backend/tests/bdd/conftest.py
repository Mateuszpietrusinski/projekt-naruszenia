"""Shared pytest-bdd configuration for the BDD layer.

The base directory ``tests/bdd/features`` is set in ``pyproject.toml``
(``[tool.pytest.ini_options].bdd_features_base_dir``). Step modules under
``tests/bdd/steps/`` are auto-discovered when imported by a test module.
"""
