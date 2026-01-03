"""
Model Selector UI - Interactive selection of Ollama models
Supports both terminal and GUI interfaces
"""

import ollama
from typing import Optional, List, Dict
from loguru import logger
import json
import os
from pathlib import Path


class ModelSelector:
    """Interactive model selector for Ollama"""

    def __init__(self, config_file: str = ".model_config.json"):
        self.config_file = config_file
        self.available_models = []
        self.selected_model = None

    def get_available_models(self) -> List[Dict]:
        """Fetch available Ollama models"""
        try:
            response = ollama.list()

            # Handle both dict and object responses
            if hasattr(response, 'models'):
                models = response.models
            elif isinstance(response, dict):
                models = response.get('models', [])
            else:
                models = []

            self.available_models = []
            for model in models:
                # Handle both dict and object model entries
                if hasattr(model, 'model'):
                    # Object-style response
                    name = model.model
                    size = getattr(model, 'size', 0)
                    modified = getattr(model, 'modified_at', '')
                    details = getattr(model, 'details', {})
                    family = getattr(details, 'family', 'unknown') if details else 'unknown'
                elif isinstance(model, dict):
                    # Dict-style response
                    name = model.get('model', model.get('name', ''))
                    size = model.get('size', 0)
                    modified = model.get('modified_at', '')
                    family = model.get('details', {}).get('family', 'unknown')
                else:
                    continue

                self.available_models.append({
                    'name': name,
                    'size': size,
                    'modified': modified,
                    'family': family
                })

            return self.available_models
        except Exception as e:
            logger.error(f"Failed to fetch Ollama models: {e}")
            return []

    def format_model_info(self, model: Dict) -> str:
        """Format model information for display"""
        name = model['name']
        size = model['size'] / (1024**3)  # Convert to GB
        family = model['family']
        return f"{name:<30} ({size:.1f} GB, {family})"

    def load_saved_model(self) -> Optional[str]:
        """Load previously selected model"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    return config.get('selected_model')
            except:
                return None
        return None

    def save_selected_model(self, model_name: str):
        """Save selected model to config"""
        config = {
            'selected_model': model_name,
            'timestamp': str(Path.cwd())
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)

    def select_model_terminal(self) -> Optional[str]:
        """Terminal-based model selection using inquirer"""
        try:
            import inquirer
            from rich.console import Console
            from rich.table import Table

            console = Console()

            # Display header
            console.print("\n[bold cyan]🤖 Ollama Model Selector[/bold cyan]\n")

            # Get available models
            models = self.get_available_models()

            if not models:
                console.print("[red]❌ No Ollama models found![/red]")
                console.print("[yellow]Download a model with:[/yellow] ollama pull llama3.1")
                return None

            # Display models in a table
            table = Table(title="Available Models", show_header=True)
            table.add_column("Model Name", style="cyan")
            table.add_column("Size", justify="right", style="green")
            table.add_column("Family", style="yellow")

            for model in models:
                size = model['size'] / (1024**3)
                table.add_row(
                    model['name'],
                    f"{size:.1f} GB",
                    model['family']
                )

            console.print(table)
            console.print()

            # Check for saved model
            saved_model = self.load_saved_model()
            if saved_model:
                console.print(f"[dim]Previously selected: {saved_model}[/dim]\n")

            # Create selection menu
            choices = [model['name'] for model in models]

            questions = [
                inquirer.List(
                    'model',
                    message="Select the Ollama model to use",
                    choices=choices,
                    default=saved_model if saved_model in choices else choices[0]
                )
            ]

            answers = inquirer.prompt(questions)

            if answers:
                selected = answers['model']
                self.save_selected_model(selected)
                console.print(f"\n[green]✅ Selected model: {selected}[/green]\n")
                return selected

            return None

        except ImportError:
            # Fallback to simple input if inquirer not available
            return self._select_model_simple()
        except Exception as e:
            logger.error(f"Error in terminal selection: {e}")
            return self._select_model_simple()

    def _select_model_simple(self) -> Optional[str]:
        """Simple fallback selection without inquirer"""
        print("\n" + "="*60)
        print("🤖 Ollama Model Selector")
        print("="*60 + "\n")

        models = self.get_available_models()

        if not models:
            print("❌ No Ollama models found!")
            print("Download a model with: ollama pull llama3.1")
            return None

        print("Available models:\n")
        for i, model in enumerate(models, 1):
            size = model['size'] / (1024**3)
            print(f"{i}. {model['name']:<30} ({size:.1f} GB, {model['family']})")

        saved_model = self.load_saved_model()
        if saved_model:
            print(f"\nPreviously selected: {saved_model}")

        print()
        while True:
            try:
                choice = input(f"Select model [1-{len(models)}]: ").strip()
                idx = int(choice) - 1

                if 0 <= idx < len(models):
                    selected = models[idx]['name']
                    self.save_selected_model(selected)
                    print(f"\n✅ Selected model: {selected}\n")
                    return selected
                else:
                    print("Invalid choice. Try again.")
            except (ValueError, KeyboardInterrupt):
                print("\nSelection cancelled.")
                return None

    def select_model_gui(self) -> Optional[str]:
        """GUI-based model selection using Tkinter"""
        try:
            import tkinter as tk
            from tkinter import ttk, messagebox

            selected_model = [None]  # Use list to modify in nested function

            def on_select():
                selection = listbox.curselection()
                if selection:
                    idx = selection[0]
                    selected_model[0] = models[idx]['name']
                    self.save_selected_model(selected_model[0])
                    root.destroy()

            def on_cancel():
                root.destroy()

            # Get models
            models = self.get_available_models()

            if not models:
                messagebox.showerror(
                    "No Models",
                    "No Ollama models found!\n\nDownload with: ollama pull llama3.1"
                )
                return None

            # Create window
            root = tk.Tk()
            root.title("Ollama Model Selector")
            root.geometry("600x400")
            root.resizable(False, False)

            # Title
            title_label = tk.Label(
                root,
                text="🤖 Select Ollama Model",
                font=("Arial", 16, "bold")
            )
            title_label.pack(pady=10)

            # Saved model info
            saved_model = self.load_saved_model()
            if saved_model:
                saved_label = tk.Label(
                    root,
                    text=f"Previously selected: {saved_model}",
                    font=("Arial", 9),
                    fg="gray"
                )
                saved_label.pack()

            # Frame for listbox
            frame = tk.Frame(root)
            frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

            # Scrollbar
            scrollbar = tk.Scrollbar(frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            # Listbox
            listbox = tk.Listbox(
                frame,
                yscrollcommand=scrollbar.set,
                font=("Courier", 10),
                selectmode=tk.SINGLE
            )
            listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.config(command=listbox.yview)

            # Populate listbox
            for model in models:
                size = model['size'] / (1024**3)
                display_text = f"{model['name']:<30} ({size:.1f} GB, {model['family']})"
                listbox.insert(tk.END, display_text)

            # Select saved model if exists
            if saved_model:
                for i, model in enumerate(models):
                    if model['name'] == saved_model:
                        listbox.selection_set(i)
                        listbox.see(i)
                        break
            else:
                listbox.selection_set(0)

            # Buttons
            button_frame = tk.Frame(root)
            button_frame.pack(pady=10)

            select_btn = tk.Button(
                button_frame,
                text="Select",
                command=on_select,
                width=15,
                bg="#4CAF50",
                fg="white",
                font=("Arial", 10, "bold")
            )
            select_btn.pack(side=tk.LEFT, padx=5)

            cancel_btn = tk.Button(
                button_frame,
                text="Cancel",
                command=on_cancel,
                width=15,
                font=("Arial", 10)
            )
            cancel_btn.pack(side=tk.LEFT, padx=5)

            # Double-click to select
            listbox.bind('<Double-Button-1>', lambda e: on_select())

            # Center window
            root.update_idletasks()
            width = root.winfo_width()
            height = root.winfo_height()
            x = (root.winfo_screenwidth() // 2) - (width // 2)
            y = (root.winfo_screenheight() // 2) - (height // 2)
            root.geometry(f'{width}x{height}+{x}+{y}')

            root.mainloop()

            return selected_model[0]

        except ImportError:
            logger.warning("Tkinter not available, falling back to terminal")
            return self.select_model_terminal()
        except Exception as e:
            logger.error(f"GUI error: {e}")
            return self.select_model_terminal()

    def select_model(self, use_gui: bool = True) -> Optional[str]:
        """Select model with automatic UI detection"""
        # Check if running in GUI environment
        if use_gui and os.name == 'nt':  # Windows
            return self.select_model_gui()
        else:
            return self.select_model_terminal()


def get_selected_model(force_reselect: bool = False, use_gui: bool = True) -> str:
    """
    Get the selected Ollama model

    Args:
        force_reselect: Force model reselection even if saved
        use_gui: Use GUI selector (Windows) or terminal

    Returns:
        Selected model name
    """
    selector = ModelSelector()

    # Check for saved model
    if not force_reselect:
        saved_model = selector.load_saved_model()
        if saved_model:
            # Verify model still exists
            available = [m['name'] for m in selector.get_available_models()]
            if saved_model in available:
                logger.info(f"Using saved model: {saved_model}")
                return saved_model

    # Interactive selection
    selected = selector.select_model(use_gui=use_gui)

    if not selected:
        # Fallback to default
        logger.warning("No model selected, using default: llama3.1")
        return "llama3.1"

    return selected


if __name__ == "__main__":
    # Test the selector
    print("Testing Model Selector...\n")

    # Test terminal mode
    print("1. Terminal mode:")
    model = get_selected_model(force_reselect=True, use_gui=False)
    print(f"Selected: {model}\n")

    # Test GUI mode (Windows only)
    if os.name == 'nt':
        print("2. GUI mode:")
        model = get_selected_model(force_reselect=True, use_gui=True)
        print(f"Selected: {model}")
