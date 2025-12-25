"""
Chat History Manager for BA1.0
Provides GUI components for session management
"""

import gradio as gr
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from conversation_logger import ConversationLogger


class ChatHistoryManager:
    """Manages chat history display and session switching."""
    
    def __init__(self, conversation_logger: ConversationLogger):
        self.logger = conversation_logger
    
    def get_sessions_grouped_by_date(self) -> Dict[str, List[Dict]]:
        """Get sessions grouped by date (Today, Yesterday, Last 7 Days, Older)."""
        sessions = self.logger.get_recent_sessions(limit=100)
        
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = today_start - timedelta(days=1)
        week_start = today_start - timedelta(days=7)
        
        grouped = {
            "Heute": [],
            "Gestern": [],
            "Letzte 7 Tage": [],
            "Älter": []
        }
        
        for session in sessions:
            last_activity = datetime.fromisoformat(session['last_activity'])
            
            if last_activity >= today_start:
                grouped["Heute"].append(session)
            elif last_activity >= yesterday_start:
                grouped["Gestern"].append(session)
            elif last_activity >= week_start:
                grouped["Letzte 7 Tage"].append(session)
            else:
                grouped["Älter"].append(session)
        
        return grouped
    
    def format_session_list(self) -> str:
        """Format sessions as Markdown list."""
        grouped = self.get_sessions_grouped_by_date()
        
        output = []
        
        for group_name, sessions in grouped.items():
            if sessions:
                output.append(f"### {group_name}")
                output.append("")
                
                for session in sessions:
                    session_id = session['session_id']
                    summary = session.get('summary') or self._generate_summary(session_id)
                    message_count = session['message_count']
                    
                    # Shorten summary for display
                    display_summary = summary[:50] + "..." if len(summary) > 50 else summary
                    
                    output.append(f"- **{display_summary}** ({message_count} Messages)")
                    output.append(f"  `{session_id}`")
                    output.append("")
        
        if not any(grouped.values()):
            output.append("*Keine Chat-Historie vorhanden*")
        
        return "\n".join(output)
    
    def _generate_summary(self, session_id: str) -> str:
        """Generate summary from first user message."""
        history = self.logger.get_session_history(session_id, limit=5)
        
        # Find first user message
        for msg in history:
            if msg['role'] == 'user':
                content = msg['content']
                # Take first 50 chars
                return content[:50].strip()
        
        return f"Conversation {session_id[:8]}"
    
    def load_session(self, session_id: str) -> List[Dict]:
        """Load session history in Gradio Chatbot format."""
        history = self.logger.get_session_history(session_id)
        
        # Convert to Gradio format
        gradio_history = []
        for msg in history:
            if msg['role'] == 'user':
                gradio_history.append({"role": "user", "content": msg['content']})
            elif msg['role'] == 'assistant':
                gradio_history.append({"role": "assistant", "content": msg['content']})
        
        return gradio_history
    
    def rename_session(self, session_id: str, new_name: str) -> bool:
        """Rename a session (update summary field)."""
        import sqlite3
        
        try:
            conn = sqlite3.connect(self.logger.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE sessions
                SET summary = ?
                WHERE session_id = ?
            """, (new_name, session_id))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error renaming session: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its messages."""
        import sqlite3
        
        try:
            conn = sqlite3.connect(self.logger.db_path)
            cursor = conn.cursor()
            
            # Delete messages
            cursor.execute("""
                DELETE FROM conversations
                WHERE session_id = ?
            """, (session_id,))
            
            # Delete session
            cursor.execute("""
                DELETE FROM sessions
                WHERE session_id = ?
            """, (session_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error deleting session: {e}")
            return False
    
    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Get session information."""
        import sqlite3
        
        try:
            conn = sqlite3.connect(self.logger.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT session_id, started_at, last_activity, message_count, summary
                FROM sessions
                WHERE session_id = ?
            """, (session_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    "session_id": row[0],
                    "started_at": row[1],
                    "last_activity": row[2],
                    "message_count": row[3],
                    "summary": row[4]
                }
            return None
        except Exception as e:
            print(f"Error getting session info: {e}")
            return None
