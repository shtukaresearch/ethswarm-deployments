"""Path management utilities for ethswarm-deployments library.

The library supports two cache locations:

``project`` (default)
    A ``.ethswarm-deployments`` directory inside the current working
    directory. This keeps the cache local to the project being worked on
    and never writes to the user's home directory.

``user``
    An ``ethswarm-deployments`` directory inside the user's XDG cache home
    (``$XDG_CACHE_HOME``, defaulting to ``~/.cache``). This is shared across
    all projects for the current user.

The location can be selected explicitly (via an argument), via the
``ETHSWARM_DEPLOYMENTS_CACHE`` environment variable, or it falls back to
``project``. See :func:`resolve_cache_dir` for the precedence rules.
"""

import enum
import os
from pathlib import Path
from typing import Optional, Union

#: Name of the project-local cache directory (hidden, in the working directory).
PROJECT_CACHE_DIR_NAME = ".ethswarm-deployments"

#: Name of the user-level cache directory (inside the XDG cache home).
USER_CACHE_DIR_NAME = "ethswarm-deployments"

#: Environment variable for the XDG cache home, per the XDG Base Directory spec.
XDG_CACHE_HOME_ENV_VAR = "XDG_CACHE_HOME"

#: Name of the cache file inside the cache directory.
CACHE_FILE_NAME = "deployments.json"

#: Environment variable used to override the default cache location. Its value
#: may be the literal ``"project"`` or ``"user"`` to select a named location,
#: or any other value, which is interpreted as a filesystem path.
CACHE_ENV_VAR = "ETHSWARM_DEPLOYMENTS_CACHE"


class CacheLocation(enum.Enum):
    """Named cache locations.

    Attributes:
        PROJECT: ``./.ethswarm-deployments`` in the current working directory.
        USER: ``ethswarm-deployments`` in the XDG cache home
            (``$XDG_CACHE_HOME``, defaulting to ``~/.cache``).
    """

    PROJECT = "project"
    USER = "user"

    def directory(self) -> Path:
        """Return the absolute cache directory for this location."""
        if self is CacheLocation.PROJECT:
            return get_project_cache_dir()
        return get_user_cache_dir()


def get_project_cache_dir() -> Path:
    """
    Get the project-local cache directory.

    Returns:
        Absolute path to ``./.ethswarm-deployments`` in the current working
        directory.
    """
    return (Path.cwd() / PROJECT_CACHE_DIR_NAME).absolute()


def get_user_cache_dir() -> Path:
    """
    Get the user-level cache directory.

    Follows the XDG Base Directory specification: the cache lives under
    ``$XDG_CACHE_HOME`` if that variable is set to an absolute path, otherwise
    under ``~/.cache``.

    Returns:
        Absolute path to ``ethswarm-deployments`` in the user's XDG cache home
        directory.
    """
    xdg_cache_home = os.environ.get(XDG_CACHE_HOME_ENV_VAR)
    if xdg_cache_home and os.path.isabs(xdg_cache_home):
        cache_home = Path(xdg_cache_home)
    else:
        cache_home = Path.home() / ".cache"

    return (cache_home / USER_CACHE_DIR_NAME).absolute()


def resolve_cache_dir(
    cache_dir: Optional[Union[Path, str, os.PathLike]] = None,
    location: Optional[Union["CacheLocation", str]] = None,
) -> Path:
    """
    Resolve the cache directory to use, following a fixed precedence.

    The first matching rule wins:

    1. An explicit ``cache_dir`` path argument.
    2. An explicit ``location`` argument (``CacheLocation`` or the strings
       ``"project"`` / ``"user"``).
    3. The ``ETHSWARM_DEPLOYMENTS_CACHE`` environment variable, interpreted as
       a named location (``"project"`` / ``"user"``) or otherwise as a path.
    4. The default project location (``./.ethswarm-deployments``).

    Args:
        cache_dir: Explicit cache directory path, or None.
        location: Explicit named location, or None.

    Returns:
        Absolute path to the resolved cache directory.

    Raises:
        ValueError: If ``location`` is a string that is not a valid location.
    """
    # 1. Explicit path argument.
    if cache_dir is not None:
        return Path(cache_dir).absolute()

    # 2. Explicit named location argument.
    if location is not None:
        return CacheLocation(location).directory()

    # 3. Environment variable override (named location or path).
    env_value = os.environ.get(CACHE_ENV_VAR)
    if env_value:
        if env_value in (loc.value for loc in CacheLocation):
            return CacheLocation(env_value).directory()
        return Path(env_value).absolute()

    # 4. Default project location.
    return get_project_cache_dir()


def get_cache_path(
    cache_root: Optional[Union[Path, str, os.PathLike]] = None,
) -> Path:
    """
    Get the deployment cache file path within a cache directory.

    Args:
        cache_root: Cache directory. If None, resolves via
            :func:`resolve_cache_dir` (project location by default).

    Returns:
        Path to ``deployments.json`` inside the cache directory.
    """
    if cache_root is None:
        cache_root = resolve_cache_dir()
    else:
        cache_root = Path(cache_root).absolute()

    return cache_root / CACHE_FILE_NAME
