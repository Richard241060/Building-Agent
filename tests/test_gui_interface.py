"""
Unit tests for GUI interface
Tests GUI components and interactions.
"""
import pytest
from unittest.mock import Mock, patch


@pytest.mark.unit
@pytest.mark.gui
class TestGUIInterface:
    """Tests for GUI interface."""

    @patch('tkinter.Tk')
    def test_gui_initialization(self, mock_tk):
        """GUI can be initialized."""
        from gui.interface import GUIInterface

        gui = GUIInterface()
        assert gui is not None

    @patch('tkinter.Tk')
    def test_send_message(self, mock_tk):
        """Send message through GUI."""

        gui = GUIInterface()
        callback = Mock()
        gui.set_message_callback(callback)

        gui.send_message("Test message")
        callback.assert_called_with("Test message")

    @patch('tkinter.Tk')
    def test_display_response(self, mock_tk):
        """Display response in GUI."""

        gui = GUIInterface()
        gui.display_response("Response text")

        # Verify response was added to display
        assert gui.get_last_response() == "Response text"

    @patch('tkinter.Tk')
    def test_clear_conversation(self, mock_tk):
        """Clear conversation history."""

        gui = GUIInterface()
        gui.display_response("Message 1")
        gui.display_response("Message 2")

        gui.clear_conversation()

        assert gui.get_message_count() == 0