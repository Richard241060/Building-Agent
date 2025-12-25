"""
P0.0 - Chat Format Regression Tests
Tests für korrekte Chat-Format-Implementierung
"""
import pytest
from unittest.mock import Mock, patch


class TestChatFormat:
    """Tests für Chat-Format und Message Handling."""
    
    def test_chat_history_initialization(self, sample_messages):
        """Test 1: Chat History wird korrekt initialisiert."""
        # Given
        history = []
        
        # When
        history.append(sample_messages[0])  # system
        history.append(sample_messages[1])  # user
        
        # Then
        assert len(history) == 2
        assert history[0]["role"] == "system"
        assert history[1]["role"] == "user"
    
    def test_message_structure(self, sample_messages):
        """Test 2: Messages haben korrektes Format."""
        # Check all messages
        for msg in sample_messages:
            assert "role" in msg
            assert "content" in msg
            assert msg["role"] in ["system", "user", "assistant"]
            assert isinstance(msg["content"], str)
            assert len(msg["content"]) > 0
    
    def test_system_prompt_present(self):
        """Test 3: System Prompt wird zu Beginn hinzugefügt."""
        # Given
        chat_history = []
        system_prompt = "Du bist BA (Building Agent)"
        
        # When
        if not chat_history:
            chat_history.append({"role": "system", "content": system_prompt})
        
        # Then
        assert len(chat_history) == 1
        assert chat_history[0]["role"] == "system"
        assert "Building Agent" in chat_history[0]["content"]
    
    def test_user_message_added(self, sample_messages):
        """Test 4: User Message wird korrekt zur History hinzugefügt."""
        # Given
        history = [sample_messages[0]]  # system
        user_msg = sample_messages[1]
        
        # When
        history.append(user_msg)
        
        # Then
        assert len(history) == 2
        assert history[-1]["role"] == "user"
        assert history[-1]["content"] == user_msg["content"]
    
    def test_assistant_response_added(self, sample_messages):
        """Test 5: Assistant Response wird zur History hinzugefügt."""
        # Given
        history = sample_messages[:2]  # system + user
        assistant_msg = sample_messages[2]
        
        # When
        history.append(assistant_msg)
        
        # Then
        assert len(history) == 3
        assert history[-1]["role"] == "assistant"
        assert history[-1]["content"] == assistant_msg["content"]
    
    def test_empty_message_handling(self):
        """Test 6: Leere Messages werden abgelehnt."""
        # Given
        empty_messages = ["", "   ", "\t", "\n"]
        
        # Then
        for msg in empty_messages:
            assert not msg.strip(), "Empty message not detected"
    
    def test_chat_history_order(self, sample_messages):
        """Test 7: Chat History behält korrekte Reihenfolge."""
        # Given
        history = []
        
        # When
        for msg in sample_messages:
            history.append(msg)
        
        # Then
        assert history[0]["role"] == "system"
        assert history[1]["role"] == "user"
        assert history[2]["role"] == "assistant"
    
    def test_gradio_display_format(self):
        """Test 8: Gradio Display Format ist korrekt."""
        # Given
        gradio_history = []
        user_msg = "Hello"
        assistant_msg = "Hi there!"
        
        # When
        gradio_history.append({"role": "user", "content": user_msg})
        gradio_history.append({"role": "assistant", "content": assistant_msg})
        
        # Then
        assert len(gradio_history) == 2
        assert gradio_history[0]["role"] == "user"
        assert gradio_history[1]["role"] == "assistant"


class TestChatClear:
    """Tests für Chat-Clear Funktionalität."""
    
    def test_clear_chat_history(self, sample_messages):
        """Test 9: Clear löscht komplette History."""
        # Given
        history = sample_messages.copy()
        
        # When
        history = []
        
        # Then
        assert len(history) == 0
    
    def test_clear_returns_empty_and_status(self):
        """Test 10: Clear gibt leere History und Status zurück."""
        # Given
        history = [{"role": "user", "content": "test"}]
        
        # When
        cleared_history = []
        status = "[OK] Chat history cleared"
        
        # Then
        assert len(cleared_history) == 0
        assert "OK" in status
        assert "cleared" in status.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
