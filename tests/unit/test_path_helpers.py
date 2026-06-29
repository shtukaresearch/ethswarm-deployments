"""Unit tests for path helper functions."""

from pathlib import Path

import pytest

from ethswarm_deployments.paths import (
    CACHE_ENV_VAR,
    CacheLocation,
    get_cache_path,
    get_project_cache_dir,
    get_user_cache_dir,
    resolve_cache_dir,
)


class TestGetProjectCacheDir:
    """Test the get_project_cache_dir function."""

    def test_returns_path_in_working_directory(self):
        """Test that the project cache dir is in the working directory."""
        cache_dir = get_project_cache_dir()

        assert isinstance(cache_dir, Path)
        assert cache_dir.name == ".ethswarm-deployments"
        assert cache_dir.parent == Path.cwd()

    def test_returns_absolute_path(self):
        """Test that returned path is absolute."""
        assert get_project_cache_dir().is_absolute()

    def test_consistent_across_calls(self):
        """Test that multiple calls return the same path."""
        assert get_project_cache_dir() == get_project_cache_dir()


class TestGetUserCacheDir:
    """Test the get_user_cache_dir function."""

    def test_defaults_to_dot_cache(self, monkeypatch):
        """Without XDG_CACHE_HOME, the user cache dir is ~/.cache/ethswarm-deployments."""
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
        cache_dir = get_user_cache_dir()

        assert isinstance(cache_dir, Path)
        assert cache_dir.name == "ethswarm-deployments"
        assert cache_dir.parent == Path.home() / ".cache"

    def test_honors_xdg_cache_home(self, tmp_path: Path, monkeypatch):
        """An absolute XDG_CACHE_HOME is used as the cache home."""
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
        assert get_user_cache_dir() == tmp_path / "ethswarm-deployments"

    def test_ignores_relative_xdg_cache_home(self, monkeypatch):
        """A non-absolute XDG_CACHE_HOME is ignored per the XDG spec."""
        monkeypatch.setenv("XDG_CACHE_HOME", "relative/cache")
        assert get_user_cache_dir() == Path.home() / ".cache" / "ethswarm-deployments"

    def test_returns_absolute_path(self, monkeypatch):
        """Test that returned path is absolute."""
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
        assert get_user_cache_dir().is_absolute()


class TestCacheLocation:
    """Test the CacheLocation enum."""

    def test_project_directory(self):
        """PROJECT resolves to the project cache dir."""
        assert CacheLocation.PROJECT.directory() == get_project_cache_dir()

    def test_user_directory(self):
        """USER resolves to the user cache dir."""
        assert CacheLocation.USER.directory() == get_user_cache_dir()

    def test_constructed_from_string(self):
        """The enum accepts the bare location strings."""
        assert CacheLocation("project") is CacheLocation.PROJECT
        assert CacheLocation("user") is CacheLocation.USER


class TestResolveCacheDir:
    """Test the resolve_cache_dir precedence rules."""

    def test_explicit_cache_dir_wins(self, tmp_path: Path, monkeypatch):
        """An explicit path argument takes precedence over everything else."""
        monkeypatch.setenv(CACHE_ENV_VAR, "user")
        custom = tmp_path / "custom"
        assert resolve_cache_dir(custom, location="user") == custom.absolute()

    def test_explicit_location_wins_over_env(self, monkeypatch):
        """An explicit location argument takes precedence over the env var."""
        monkeypatch.setenv(CACHE_ENV_VAR, "user")
        assert resolve_cache_dir(location="project") == get_project_cache_dir()

    def test_env_named_location(self, monkeypatch):
        """A named-location env var selects that location."""
        monkeypatch.setenv(CACHE_ENV_VAR, "user")
        assert resolve_cache_dir() == get_user_cache_dir()

    def test_env_path(self, tmp_path: Path, monkeypatch):
        """A non-named env var value is treated as a path."""
        monkeypatch.setenv(CACHE_ENV_VAR, str(tmp_path / "env_cache"))
        assert resolve_cache_dir() == (tmp_path / "env_cache").absolute()

    def test_default_is_project(self, monkeypatch):
        """With no overrides, the project location is used."""
        monkeypatch.delenv(CACHE_ENV_VAR, raising=False)
        assert resolve_cache_dir() == get_project_cache_dir()

    def test_invalid_location_raises(self):
        """An unknown location string raises ValueError."""
        with pytest.raises(ValueError):
            resolve_cache_dir(location="nonsense")


class TestGetCachePath:
    """Test the get_cache_path function."""

    def test_returns_path_object(self):
        """Test that function returns a Path object."""
        assert isinstance(get_cache_path(), Path)

    def test_default_path_in_working_directory(self, monkeypatch):
        """Test that default path is in ./.ethswarm-deployments/."""
        monkeypatch.delenv(CACHE_ENV_VAR, raising=False)
        deployments_path = get_cache_path()

        assert deployments_path.parent == Path.cwd() / ".ethswarm-deployments"

    def test_default_filename(self):
        """Test that default filename is correct."""
        assert get_cache_path().name == "deployments.json"

    def test_custom_cache_root(self, tmp_path: Path):
        """Test using a custom cache root directory."""
        custom_root = tmp_path / "custom_cache"
        deployments_path = get_cache_path(cache_root=custom_root)

        assert deployments_path.parent == custom_root
        assert deployments_path.name == "deployments.json"

    def test_custom_cache_root_as_string(self, tmp_path: Path):
        """Test that custom cache root can be provided as string."""
        custom_root = str(tmp_path / "string_cache")
        deployments_path = get_cache_path(cache_root=custom_root)

        assert deployments_path.parent == Path(custom_root)

    def test_none_cache_root_uses_default(self, monkeypatch):
        """Test that None cache_root parameter uses default."""
        monkeypatch.delenv(CACHE_ENV_VAR, raising=False)
        assert get_cache_path(cache_root=None) == get_cache_path()

    def test_path_is_absolute(self):
        """Test that returned path is absolute."""
        assert get_cache_path().is_absolute()

    def test_relative_custom_root_converted_to_absolute(self, tmp_path: Path, monkeypatch):
        """Test that relative custom root is converted to absolute path."""
        monkeypatch.chdir(tmp_path)
        deployments_path = get_cache_path(cache_root="relative_cache")

        assert deployments_path.is_absolute()
