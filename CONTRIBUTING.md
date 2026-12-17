# Contributing

Suggest a project or a correction through an issue or pull request. Include its official repository URL, a concise English description and a suitable category. State whether it is archived or requires an account, subscription or external service. Avoid credentials, personal configuration, affiliate links and copied upstream documentation.

For catalog changes, edit `catalog.json`. Give each repository one primary category and describe what it does without promising safety or compatibility.

Run `python automation/catalog.py` from the repository root to regenerate the README list, CSV export and website. Run `python automation/catalog.py --check` to verify the generated files before opening a pull request. Both commands use Python 3.10 or later and run offline.
