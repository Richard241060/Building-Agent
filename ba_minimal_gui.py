"""
BA1.0 v3 - MINIMAL GUI
Single Page: Chat + Scratchpad + Status
"""

# Replace the create_interface() method in BA10 class with this:

def create_interface(self) -> gr.Blocks:
    """Create minimal single-page Gradio interface."""
    tool_count = len(self.loaded_tools) if self.loaded_tools else 0
    
    with gr.Blocks(title="BA1.0 - Building Agent", theme=gr.themes.Soft()) as interface:
        gr.Markdown("# BA1.0 v3 - Building Agent")
        gr.Markdown(f"*AI-Powered Code Generation & Assistance | {tool_count} Tools Available*")
        
        # Mode Switcher
        with gr.Row():
            chat_mode_btn = gr.Button("💬 Chat Mode (Fast)", variant="primary", scale=1)
            build_mode_btn = gr.Button("🏗️ Build Mode (Powerful)", variant="secondary", scale=1)
            mode_status = gr.Textbox(
                value=self.model_manager.get_current_model_info(),
                show_label=False,
                interactive=False,
                lines=3,
                scale=2
            )
        
        gr.Markdown("---")
        
        # Main Chat Section
        gr.Markdown("## 💬 Conversation")
        
        chatbot = gr.Chatbot(
            label="Chat",
            height=400,
            show_copy_button=True,
            type='messages'
        )
        
        with gr.Row():
            msg_input = gr.Textbox(
                label="Your Message",
                placeholder="Type your message and press Enter...",
                lines=3,
                scale=4,
                submit_btn=True
            )
            with gr.Column(scale=1, min_width=100):
                send_btn = gr.Button("Send", variant="primary", size="lg")
                clear_btn = gr.Button("Clear", variant="secondary")
        
        gr.Markdown("---")
        
        # Scratchpad Section
        gr.Markdown("## 📝 Scratchpad (Persistent Notes)")
        
        scratchpad_content = gr.Textbox(
            value=self.load_scratchpad(),
            lines=10,
            placeholder="Your notes are saved automatically...",
            show_label=False
        )
        
        with gr.Row():
            save_scratchpad_btn = gr.Button("💾 Save Notes", variant="primary")
            reload_scratchpad_btn = gr.Button("🔄 Reload", variant="secondary")
            scratchpad_status = gr.Textbox(
                show_label=False,
                interactive=False,
                scale=2
            )
        
        gr.Markdown("---")
        
        # Status Section (Collapsible)
        with gr.Accordion("📊 System Status", open=False):
            status_display = gr.Textbox(
                value=self.get_status(),
                lines=20,
                show_label=False,
                interactive=False
            )
            refresh_status_btn = gr.Button("🔄 Refresh Status")
        
        gr.Markdown("---")
        
        # Exit Button
        with gr.Row():
            exit_btn = gr.Button("🚪 Exit BA", variant="stop")
        
        exit_status = gr.Textbox(show_label=False, interactive=False, visible=False)
        
        # Event Handlers
        chat_mode_btn.click(
            fn=self.switch_to_chat_mode,
            outputs=[mode_status]
        )
        
        build_mode_btn.click(
            fn=self.switch_to_build_mode,
            outputs=[mode_status]
        )
        
        send_btn.click(
            fn=self.chat,
            inputs=[msg_input, chatbot],
            outputs=[chatbot]
        ).then(
            fn=lambda: "",
            outputs=[msg_input]
        )
        
        msg_input.submit(
            fn=self.chat,
            inputs=[msg_input, chatbot],
            outputs=[chatbot]
        ).then(
            fn=lambda: "",
            outputs=[msg_input]
        )
        
        clear_btn.click(
            fn=lambda: ([], ""),
            outputs=[chatbot, msg_input]
        )
        
        save_scratchpad_btn.click(
            fn=self.save_scratchpad,
            inputs=[scratchpad_content],
            outputs=[scratchpad_status]
        )
        
        reload_scratchpad_btn.click(
            fn=self.load_scratchpad,
            outputs=[scratchpad_content]
        )
        
        refresh_status_btn.click(
            fn=self.get_status,
            outputs=[status_display]
        )
        
        def exit_app():
            return gr.update(
                value="👋 BA is shutting down. Close this tab and press Ctrl+C in terminal.",
                visible=True
            )
        
        exit_btn.click(fn=exit_app, outputs=[exit_status])
        
        gr.Markdown("*BA1.0 v3 - Minimal Interface | Orchestrator-Ready*")
    
    return interface
