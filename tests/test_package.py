import re

import assay


def test_version_is_semver() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+.*", assay.__version__)
