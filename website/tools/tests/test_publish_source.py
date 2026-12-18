import importlib.util
from pathlib import Path
from unittest.mock import patch

import pytest

spec = importlib.util.spec_from_file_location(
    "publish_source", Path(__file__).resolve().parents[1] / "publish_source.py",
)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


def test_unprivileged_call_never_reads_credentials_or_pushes():
    with patch.object(publisher.os, "geteuid", return_value=1000):
        with patch.object(publisher, "publish") as publish:
            with pytest.raises(SystemExit, match="authorized publisher"):
                publisher.main([])
            publish.assert_not_called()


def test_fixed_command_refuses_caller_selected_repo_or_ref():
    with patch.object(publisher.os, "geteuid", return_value=0):
        with patch.object(publisher, "publish") as publish:
            with pytest.raises(SystemExit, match="takes no arguments"):
                publisher.main(["/tmp/substitute"])
            publish.assert_not_called()


def test_diverged_mirror_refuses_push():
    with patch.object(publisher, "git", side_effect=[
        "diverged refs/heads/main", RuntimeError("not an ancestor"),
    ]) as git:
        with pytest.raises(RuntimeError, match="not an ancestor"):
            publisher.publish_git_mirror("https://example.org", "user", "fake", "approved")
        assert [call.args[0] for call in git.call_args_list] == ["ls-remote", "merge-base"]
