"""
State preservation system for plugin hot-reload.

Handles saving and restoring plugin state across reloads.
"""

from typing import Any, Dict
import json
import logging
from pathlib import Path

from .exceptions import StatePreservationError


logger = logging.getLogger(__name__)


class StatePreserver:
    """
    Preserves and restores plugin state during hot-reload operations.

    Only serializable attributes are preserved. Complex objects like
    threads, file handles, or sockets are skipped.
    """

    def __init__(self):
        """Initialize the state preserver."""
        self.excluded_prefixes = ('_', '__')
        self.excluded_types = (
            type,
            type(lambda: None),  # function type
            type(self.__init__)  # method type
        )

    def save_state(self, plugin: Any) -> Dict[str, Any]:
        """
        Save serializable state from a plugin instance.

        Args:
            plugin: Plugin instance to save state from

        Returns:
            Dictionary containing saved state

        Raises:
            StatePreservationError: If state cannot be saved
        """
        state = {}
        plugin_name = getattr(plugin, 'name', 'unknown')

        try:
            for key, value in plugin.__dict__.items():
                # Skip private/protected attributes
                if any(key.startswith(prefix) for prefix in self.excluded_prefixes):
                    continue

                # Skip non-serializable types
                if isinstance(value, self.excluded_types):
                    continue

                # Try to serialize the value
                if self._is_serializable(value):
                    state[key] = value
                else:
                    logger.debug(
                        f"Skipping non-serializable attribute '{key}' "
                        f"in plugin '{plugin_name}'"
                    )

            logger.info(
                f"Saved state for plugin '{plugin_name}': "
                f"{len(state)} attributes"
            )
            return state

        except Exception as e:
            raise StatePreservationError(
                plugin_name,
                "save",
                str(e)
            )

    def restore_state(self, plugin: Any, state: Dict[str, Any]) -> bool:
        """
        Restore saved state to a plugin instance.

        Args:
            plugin: Plugin instance to restore state to
            state: Dictionary containing saved state

        Returns:
            True if restoration was successful, False otherwise
        """
        plugin_name = getattr(plugin, 'name', 'unknown')

        if not state:
            logger.info(f"No state to restore for plugin '{plugin_name}'")
            return True

        try:
            restored_count = 0
            for key, value in state.items():
                if hasattr(plugin, key):
                    try:
                        setattr(plugin, key, value)
                        restored_count += 1
                    except Exception as e:
                        logger.warning(
                            f"Failed to restore attribute '{key}' "
                            f"in plugin '{plugin_name}': {e}"
                        )

            logger.info(
                f"Restored state for plugin '{plugin_name}': "
                f"{restored_count}/{len(state)} attributes"
            )
            return True

        except Exception as e:
            logger.error(
                f"State restoration failed for plugin '{plugin_name}': {e}"
            )
            return False

    def _is_serializable(self, value: Any) -> bool:
        """
        Check if a value is JSON-serializable.

        Args:
            value: Value to check

        Returns:
            True if value is serializable, False otherwise
        """
        try:
            json.dumps(value)
            return True
        except (TypeError, ValueError, OverflowError):
            return False

    def save_to_file(self, plugin: Any, file_path: Path) -> bool:
        """
        Save plugin state to a JSON file.

        Args:
            plugin: Plugin instance to save state from
            file_path: Path to save state file

        Returns:
            True if save was successful, False otherwise
        """
        plugin_name = getattr(plugin, 'name', 'unknown')

        try:
            state = self.save_state(plugin)

            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2)

            logger.info(f"Saved state for plugin '{plugin_name}' to {file_path}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to save state for plugin '{plugin_name}' "
                f"to file: {e}"
            )
            return False

    def load_from_file(self, plugin: Any, file_path: Path) -> bool:
        """
        Load plugin state from a JSON file.

        Args:
            plugin: Plugin instance to restore state to
            file_path: Path to state file

        Returns:
            True if load was successful, False otherwise
        """
        plugin_name = getattr(plugin, 'name', 'unknown')

        try:
            if not file_path.exists():
                logger.warning(
                    f"State file not found for plugin '{plugin_name}': "
                    f"{file_path}"
                )
                return False

            with open(file_path, 'r', encoding='utf-8') as f:
                state = json.load(f)

            return self.restore_state(plugin, state)

        except Exception as e:
            logger.error(
                f"Failed to load state for plugin '{plugin_name}' "
                f"from file: {e}"
            )
            return False