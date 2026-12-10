
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from transformers import BlipProcessor, BlipForConditionalGeneration
from gtts import gTTS
import pygame
import torch
import os
import tempfile
import threading

# ==================================
# COLORS AND SETTINGS
# ==================================

BLACK = "#101010"
DARK = "#1C1C1C"
CARD = "#252525"
GOLD = "#D4AF37"
LIGHT_GOLD = "#F5D76E"
WHITE = "#FFFFFF"
GRAY = "#AAAAAA"
GREEN = "#65C18C"

HISTORY_FILE = "caption_history.txt"

selected_image = None
generated_caption = ""
photo = None
audio_file = None
processor = None
model = None
is_generating = False

# ==================================
# MAIN WINDOW
# ==================================

root = tk.Tk()
root.title("AI Vision - Image Caption Generator")
root.geometry("950x900")
root.minsize(750, 650)
root.configure(bg=BLACK)

# ==================================
# SCROLLABLE WINDOW
# ==================================

canvas = tk.Canvas(root, bg=BLACK, highlightthickness=0)
scrollbar = tk.Scrollbar(
    root, orient="vertical", command=canvas.yview
)

canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

canvas.configure(yscrollcommand=scrollbar.set)

main_frame = tk.Frame(canvas, bg=BLACK)

canvas_window = canvas.create_window(
    (0, 0), window=main_frame, anchor="nw"
)

def update_scroll(event=None):
    canvas.configure(scrollregion=canvas.bbox("all"))
    canvas.itemconfigure(
        canvas_window, width=canvas.winfo_width()
    )

main_frame.bind("<Configure>", update_scroll)
canvas.bind("<Configure>", update_scroll)

def mouse_scroll(event):
    canvas.yview_scroll(
        int(-1 * (event.delta / 120)), "units"
    )

canvas.bind_all("<MouseWheel>", mouse_scroll)

# ==================================
# HELPER FUNCTIONS
# ==================================

def set_status(message, color=LIGHT_GOLD):
    status_label.config(text=message, fg=color)

def make_button(parent, text, command, width=22):
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Arial", 11, "bold"),
        bg=GOLD,
        fg=BLACK,
        activebackground=LIGHT_GOLD,
        activeforeground=BLACK,
        width=width,
        pady=10,
        cursor="hand2",
        relief="flat",
        bd=0
    )

def make_section(parent, title):
    section = tk.Frame(
        parent,
        bg=DARK,
        highlightbackground=GOLD,
        highlightthickness=1
    )

    section.pack(fill="x", padx=35, pady=15)

    tk.Label(
        section,
        text=title,
        font=("Arial", 16, "bold"),
        bg=DARK,
        fg=GOLD
    ).pack(pady=15)

    return section

# ==================================
# HEADER
# ==================================

tk.Label(
    main_frame,
    text="AI VISION",
    font=("Arial", 30, "bold"),
    bg=BLACK,
    fg=GOLD
).pack(pady=(25, 5))

tk.Label(
    main_frame,
    text="AI IMAGE CAPTION GENERATOR",
    font=("Arial", 13, "bold"),
    bg=BLACK,
    fg=WHITE
).pack()

tk.Label(
    main_frame,
    text="Upload  •  Generate  •  Listen  •  Save",
    font=("Arial", 10),
    bg=BLACK,
    fg=GRAY
).pack(pady=10)

status_label = tk.Label(
    main_frame,
    text="Loading AI model...",
    font=("Arial", 10),
    bg=BLACK,
    fg=LIGHT_GOLD
)
status_label.pack(pady=10)

# ==================================
# IMAGE SECTION
# ==================================

image_section = make_section(
    main_frame, "01  |  UPLOAD YOUR IMAGE"
)

image_label = tk.Label(
    image_section,
    text="Select an image to get started",
    font=("Arial", 13),
    bg=CARD,
    fg=GRAY,
    width=60,
    height=15
)
image_label.pack(padx=20, pady=15)

# ==================================
# CAPTION SECTION
# ==================================

caption_section = make_section(
    main_frame, "02  |  AI CAPTION"
)

caption_label = tk.Label(
    caption_section,
    text="Your generated caption will appear here.",
    font=("Arial", 13),
    bg=CARD,
    fg=WHITE,
    wraplength=750,
    justify="center",
    padx=20,
    pady=25
)
caption_label.pack(fill="x", padx=20, pady=15)

# ==================================
# VOICE SECTION
# ==================================

voice_section = make_section(
    main_frame, "03  |  VOICE OUTPUT"
)

voice_status = tk.Label(
    voice_section,
    text="Generate a caption first",
    font=("Arial", 11),
    bg=DARK,
    fg=LIGHT_GOLD
)
voice_status.pack(pady=10)

voice_buttons = tk.Frame(voice_section, bg=DARK)
voice_buttons.pack(pady=10)

# ==================================
# HISTORY SECTION
# ==================================

history_section = make_section(
    main_frame, "04  |  CAPTION HISTORY"
)

history_box = tk.Text(
    history_section,
    height=8,
    font=("Arial", 11),
    bg=CARD,
    fg=WHITE,
    insertbackground=GOLD,
    wrap="word"
)
history_box.pack(fill="x", padx=20, pady=10)

# ==================================
# LOAD HISTORY
# ==================================

def load_history():
    history_box.delete("1.0", "end")

    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            history_box.insert("1.0", file.read())

# ==================================
# UPLOAD IMAGE
# ==================================

def upload_image():
    global selected_image, generated_caption, photo

    path = filedialog.askopenfilename(
        filetypes=[
            ("Image Files", "*.jpg *.jpeg *.png")
        ]
    )

    if not path:
        return

    try:
        selected_image = Image.open(path).convert("RGB")
        generated_caption = ""

        preview = selected_image.copy()
        preview.thumbnail((720, 450))

        photo = ImageTk.PhotoImage(preview)

        image_label.config(
            image=photo,
            text="",
            width=preview.width,
            height=preview.height
        )

        caption_label.config(
            text="Your generated caption will appear here."
        )

        voice_status.config(text="Generate a caption first")
        set_status("Image uploaded successfully!", GREEN)

    except Exception as error:
        messagebox.showerror("Image Error", str(error))

# ==================================
# GENERATE CAPTION
# ==================================

def generate_caption():
    global is_generating

    if selected_image is None:
        messagebox.showwarning(
            "Image Required",
            "Please upload an image first!"
        )
        return

    if model is None or processor is None:
        messagebox.showwarning(
            "Please Wait",
            "AI model is still loading."
        )
        return

    if is_generating:
        return

    is_generating = True
    generate_button.config(state="disabled")
    caption_label.config(text="Generating caption...")
    set_status("AI is analyzing your image...")

    image_to_process = selected_image.copy()

    def worker():
        try:
            inputs = processor(
                image_to_process,
                return_tensors="pt"
            )

            with torch.no_grad():
                output = model.generate(
                    **inputs,
                    max_new_tokens=50
                )

            result = processor.decode(
                output[0],
                skip_special_tokens=True
            )

            root.after(0, lambda: show_caption(result))

        except Exception as error:
            root.after(
                0, lambda: show_caption_error(str(error))
            )

    threading.Thread(target=worker, daemon=True).start()

def show_caption(result):
    global generated_caption, is_generating

    generated_caption = result
    caption_label.config(text=result)
    voice_status.config(text="Caption ready for voice output")

    generate_button.config(state="normal")
    is_generating = False
    set_status("Caption generated successfully!", GREEN)

def show_caption_error(error):
    global is_generating

    generate_button.config(state="normal")
    is_generating = False

    caption_label.config(text="Caption generation failed.")
    set_status("Something went wrong.")

    messagebox.showerror("Caption Error", error)

# ==================================
# COPY CAPTION
# ==================================

def copy_caption():
    if not generated_caption:
        messagebox.showwarning(
            "Warning", "Generate a caption first!"
        )
        return

    root.clipboard_clear()
    root.clipboard_append(generated_caption)
    set_status("Caption copied!", GREEN)

# ==================================
# SAVE CAPTION
# ==================================

def save_caption():
    if not generated_caption:
        messagebox.showwarning(
            "Warning", "Generate a caption first!"
        )
        return

    with open(HISTORY_FILE, "a", encoding="utf-8") as file:
        file.write(generated_caption + "\n")

    load_history()
    set_status("Caption saved successfully!", GREEN)

# ==================================
# CLEAR HISTORY
# ==================================

def clear_history():
    answer = messagebox.askyesno(
        "Clear History",
        "Are you sure you want to clear all caption history?"
    )

    if answer:
        history_box.delete("1.0", "end")

        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "w", encoding="utf-8") as file:
                file.write("")

        set_status("Caption history cleared!", GREEN)

# ==================================
# GENERATE VOICE
# ==================================

def speak_caption():
    if not generated_caption:
        messagebox.showwarning(
            "Warning", "Generate a caption first!"
        )
        return

    voice_status.config(text="Creating voice audio...")
    set_status("Generating audio...")

    caption_to_speak = generated_caption

    def voice_worker():
        try:
            temp = tempfile.NamedTemporaryFile(
                suffix=".mp3", delete=False
            )
            temp_path = temp.name
            temp.close()

            speech = gTTS(text=caption_to_speak, lang="en")
            speech.save(temp_path)

            def play_audio():
                global audio_file

                try:
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()

                    pygame.mixer.music.stop()
                    pygame.mixer.music.unload()

                    audio_file = temp_path
                    pygame.mixer.music.load(audio_file)
                    pygame.mixer.music.play()

                    voice_status.config(text="Playing audio...")
                    set_status("Audio playing!", GREEN)

                except Exception as error:
                    messagebox.showerror("Audio Error", str(error))

            root.after(0, play_audio)

        except Exception as error:
            root.after(
                0,
                lambda: messagebox.showerror(
                    "Voice Error", str(error)
                )
            )

    threading.Thread(target=voice_worker, daemon=True).start()

# ==================================
# PAUSE / RESUME / STOP
# ==================================

def pause_audio():
    if pygame.mixer.get_init():
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            voice_status.config(text="Audio paused")

def resume_audio():
    if pygame.mixer.get_init():
        pygame.mixer.music.unpause()
        voice_status.config(text="Audio playing...")

def stop_audio():
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
        voice_status.config(text="Audio stopped")

# ==================================
# SAVE AUDIO
# ==================================

def save_audio():
    if not generated_caption:
        messagebox.showwarning(
            "Warning", "Generate a caption first!"
        )
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".mp3",
        filetypes=[("MP3 Audio", "*.mp3")],
        initialfile="image_caption_audio.mp3"
    )

    if not path:
        return

    try:
        speech = gTTS(text=generated_caption, lang="en")
        speech.save(path)

        set_status("Audio saved successfully!", GREEN)
        messagebox.showinfo("Saved", "Audio saved successfully!")

    except Exception as error:
        messagebox.showerror("Save Audio Error", str(error))

# ==================================
# BUTTONS
# ==================================

make_button(
    image_section,
    "UPLOAD IMAGE",
    upload_image
).pack(pady=15)

generate_button = make_button(
    caption_section,
    "GENERATE CAPTION",
    generate_caption
)
generate_button.pack(pady=10)

make_button(
    caption_section,
    "COPY CAPTION",
    copy_caption
).pack(pady=8)

make_button(
    caption_section,
    "SAVE CAPTION",
    save_caption
).pack(pady=8)

make_button(
    voice_section,
    "PLAY VOICE",
    speak_caption
).pack(pady=8)

make_button(
    voice_buttons,
    "PAUSE",
    pause_audio,
    width=10
).pack(side="left", padx=5)

make_button(
    voice_buttons,
    "RESUME",
    resume_audio,
    width=10
).pack(side="left", padx=5)

make_button(
    voice_buttons,
    "STOP",
    stop_audio,
    width=10
).pack(side="left", padx=5)

make_button(
    voice_section,
    "SAVE AUDIO",
    save_audio
).pack(pady=10)

make_button(
    history_section,
    "CLEAR HISTORY",
    clear_history
).pack(pady=10)

# ==================================
# FOOTER
# ==================================

tk.Label(
    main_frame,
    text="AI VISION  |  Powered by Python and BLIP AI",
    font=("Arial", 10),
    bg=BLACK,
    fg=GOLD
).pack(pady=25)

# ==================================
# LOAD AI MODEL IN BACKGROUND
# ==================================

def load_ai_model():
    global processor, model

    try:
        loaded_processor = BlipProcessor.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        loaded_model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        processor = loaded_processor
        model = loaded_model

        root.after(
            0,
            lambda: set_status(
                "AI model ready! Upload an image.",
                GREEN
            )
        )

    except Exception as error:
        root.after(
            0,
            lambda: set_status("AI model loading failed.")
        )

        root.after(
            0,
            lambda: messagebox.showerror(
                "Model Error", str(error)
            )
        )

# ==================================
# START APPLICATION
# ==================================

load_history()

threading.Thread(
    target=load_ai_model,
    daemon=True
).start()

root.mainloop()
