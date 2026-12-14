import threading
import tkinter as tk
from tkinter import messagebox, ttk

from modules.advisor import AdvisorError

def attach_explain_button(parent, root, advisor, get_context, on_display_result, fallback_summary, save_advisory):
    def _on_click():
        ctx = get_context()
        if ctx.get("reading") is None:
            messagebox.showinfo("Air Quality", "Check a location's air quality first.")
            return

        explain_btn.configure(state="disabled", text="explaining")
        def _worker():
            warning = None
            source = "gemini"
            try: 
                text = advisor.explain(ctx["reading"], ctx["group"], ctx.get("verdict_text", ""), ctx.get("cleanest_text", ""))
            except AdvisorError as err:
                warning = str(err)
                source = "fallback"
                text = fallback_summary(ctx["reading"], ctx["group"], ctx.get("cleanest"))  
            except Exception:
                warning = "Something unexpected went wrong with the AI explanation."
                source = "fallback"
                try:
                    text = fallback_summary(ctx["reading"], ctx["group"], ctx.get("cleanest"))
                except Exception:
                    text = "An explanation is not available right now."      
            def _finish():
                explain_btn.configure(state="normal", text="Explain with AI")
                if warning:
                    messagebox.showwarning("AI explanation unavailable", f"{warning}\n\nShowing the built-in explanation instead.")
                on_display_result(text)
                try:
                    save_advisory(ctx["reading"].location, ctx["group"], text, source)
                except Exception:
                    messagebox.showwarning("Not saved", "The explanation could not be saved to history.")    
            root.after(0, _finish)   
        threading.Thread(target=_worker, daemon=True).start()                               

                            
                              

    explain_btn = ttk.Button(parent,text="Explain with AI", command=_on_click)
    return explain_btn                          