import tkinter as tk
import speech_recognition as sr
import pyttsx3
import threading
import urllib.request
import urllib.error
import json
import os
import re

# ============================================================
#  OpenRouter API Key — environment variable se lo (secure)
#  Terminal mein set karo:
#    Windows: set OPENROUTER_API_KEY=sk-or-v1-tumhara-key
#    Linux/Mac: export OPENROUTER_API_KEY=sk-or-v1-tumhara-key
#
#  Ya seedha yahan likhdo (testing ke liye):
# ============================================================

API_KEY = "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"  # ENV se lo
# API_KEY = "sk-or-v1-tumhara-naya-key-yahan"       # Direct likhne ke liye uncomment karo


class AIVoiceCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 AI Voice Calculator")
        self.root.geometry("400x580")
        self.root.resizable(False, False)
        self.root.configure(bg='#1a1a2e')

        self.current      = "0"
        self.previous     = "0"
        self.operator     = ""
        self.should_reset = False
        self.listening    = False

        self.recognizer = sr.Recognizer()
        # FIX #1: TTS engine threading issue — har call pe naya banao
        # (global engine thread-safe nahi hota)

        self.setup_ui()
        self.root.after(500, self.calibrate)

    # ----------------------------------------------------------
    # CALIBRATION
    # ----------------------------------------------------------
    def calibrate(self):
        def _cal():
            try:
                with sr.Microphone() as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                self.root.after(0, lambda: self.status_label.config(
                    text="✅ Ready! MIC dabaao ya bolo..."))
            except Exception:
                self.root.after(0, lambda: self.status_label.config(
                    text="⚠️ Mic nahi mila — buttons use karo"))
        threading.Thread(target=_cal, daemon=True).start()

    # ----------------------------------------------------------
    # UI SETUP
    # ----------------------------------------------------------
    def setup_ui(self):
        # Title
        tk.Label(self.root, text="🤖 AI Voice Calculator",
                 font=('Arial', 14, 'bold'),
                 bg='#1a1a2e', fg='#e94560').pack(pady=(10, 0))

        # Status bar
        self.status_label = tk.Label(
            self.root, text="Loading...", font=('Arial', 10),
            bg='#1a1a2e', fg='#a8a8b3', wraplength=360)
        self.status_label.pack(pady=(2, 5))

        # Main display
        self.display = tk.Entry(
            self.root, font=('Arial', 28, 'bold'),
            bg='#16213e', fg='#e94560',
            justify='right', bd=0, state='readonly')
        self.display.pack(fill='x', padx=12, pady=(0, 5), ipady=12)

        # AI response box
        self.ai_box = tk.Text(
            self.root, font=('Arial', 11),
            bg='#0f3460', fg='#ffffff',
            height=3, bd=0, state='disabled', wrap='word')
        self.ai_box.pack(fill='x', padx=12, pady=(0, 8))

        # Button grid
        btn_frame = tk.Frame(self.root, bg='#1a1a2e')
        btn_frame.pack(fill='both', expand=True, padx=12, pady=(0, 12))

        buttons = [
            ['C',   '+/-', '%',  '/'],
            ['7',   '8',   '9',  '*'],
            ['4',   '5',   '6',  '-'],
            ['1',   '2',   '3',  '+'],
            ['MIC', '0',   '.',  '='],
        ]

        color_map = {
            'MIC': '#27ae60',
            '=':   '#e94560',
            '+':   '#e94560',
            '-':   '#e94560',
            '*':   '#e94560',
            '/':   '#e94560',
            'C':   '#533483',
            '+/-': '#533483',
            '%':   '#533483',
        }

        for r, row in enumerate(buttons):
            for c, txt in enumerate(row):
                bg  = color_map.get(txt, '#16213e')
                btn = tk.Button(
                    btn_frame, text=txt,
                    font=('Arial', 16, 'bold'),
                    bg=bg, fg='white', bd=0,
                    activebackground='#e94560',
                    command=lambda x=txt: self.btn_click(x))
                btn.grid(row=r, column=c, padx=3, pady=3,
                         sticky='nsew', ipady=10)
                if txt == 'MIC':
                    self.mic_btn = btn

        for i in range(4): btn_frame.grid_columnconfigure(i, weight=1)
        for i in range(5): btn_frame.grid_rowconfigure(i, weight=1)

    # ----------------------------------------------------------
    # BUTTON ROUTER
    # ----------------------------------------------------------
    def btn_click(self, ch):
        if ch.isdigit():
            self.input_num(ch)
        elif ch in ('+', '-', '*', '/'):
            self.input_op(ch)
        elif ch == '=':
            self.calculate()
        elif ch == 'C':
            self.clear()
        elif ch == 'MIC':
            self.start_voice()
        elif ch == '+/-':
            self.toggle_sign()
        elif ch == '.':
            self.decimal()
        elif ch == '%':
            self.percent()

    # ----------------------------------------------------------
    # CALCULATOR LOGIC
    # ----------------------------------------------------------
    def input_num(self, n):
        if self.should_reset or self.current == "0":
            self.current = n
            self.should_reset = False
        else:
            if len(self.current) < 12:
                self.current += n
        self.update_display()

    def input_op(self, op):
        if self.operator and not self.should_reset:
            self.calculate()
        self.previous     = self.current
        self.operator     = op
        self.should_reset = True

    def calculate(self):
        if not self.operator:
            return
        try:
            a = float(self.previous)
            b = float(self.current)
            ops = {
                '+': a + b,
                '-': a - b,
                '*': a * b,
                '/': a / b if b != 0 else 0,
            }
            result = float(ops[self.operator])
            if result.is_integer():
                self.current = str(int(result))
            else:
                self.current = str(round(result, 6))
        except Exception:
            self.current = "Error"
        self.operator     = ""
        self.should_reset = True
        self.update_display()

    def clear(self):
        self.current      = "0"
        self.previous     = "0"
        self.operator     = ""
        self.should_reset = False
        self.update_display()
        self.set_ai_text("🧠 Reset!")

    def toggle_sign(self):
        if self.current not in ("0", "Error"):
            if self.current.startswith('-'):
                self.current = self.current[1:]
            else:
                self.current = '-' + self.current
        self.update_display()

    def percent(self):
        try:
            self.current = str(float(self.current) / 100)
        except Exception:
            self.current = "Error"
        self.update_display()

    def decimal(self):
        if '.' not in self.current:
            self.current += '.'
        self.update_display()

    def update_display(self):
        self.display.config(state='normal')
        self.display.delete(0, tk.END)
        self.display.insert(0, self.current)
        self.display.config(state='readonly')

    def set_ai_text(self, text):
        self.ai_box.config(state='normal')
        self.ai_box.delete('1.0', tk.END)
        self.ai_box.insert('1.0', text)
        self.ai_box.config(state='disabled')

    # ----------------------------------------------------------
    # VOICE INPUT
    # ----------------------------------------------------------
    def start_voice(self):
        if self.listening:
            return
        self.listening = True
        self.mic_btn.config(bg='#e74c3c', text='⏹️')
        self.status_label.config(text="🎤 Sun raha hoon...")
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.2)
                audio = self.recognizer.listen(
                    source, timeout=5, phrase_time_limit=5)
            text = self.recognizer.recognize_google(audio, language='hi-IN')
            print(f"🎤 Suna: {text}")
            self.root.after(0, lambda: self.status_label.config(
                text=f"🎤 Suna: {text}"))
            self.ask_ai(text)
        except sr.WaitTimeoutError:
            self.root.after(0, lambda: self.status_label.config(
                text="⚠️ Kuch suna nahi — dobara try karo"))
        except sr.UnknownValueError:
            self.root.after(0, lambda: self.status_label.config(
                text="⚠️ Samajh nahi aaya — clearly bolo"))
        except Exception as e:
            print(f"Voice error: {e}")
            self.root.after(0, lambda: self.status_label.config(
                text="❌ Voice error"))
        finally:
            self.listening = False
            self.root.after(0, lambda: self.mic_btn.config(
                bg='#27ae60', text='MIC'))
            self.root.after(2000, lambda: self.status_label.config(
                text="✅ Ready!"))

    # ----------------------------------------------------------
    # AI (OPENROUTER) CALL  —  BUGS FIXED
    # ----------------------------------------------------------
    def ask_ai(self, text):
        def _ai():
            # API key check
            if not API_KEY:
                self.root.after(0, lambda: self.set_ai_text(
                    "⚠️ API Key set nahi hai!\n"
                    "OPENROUTER_API_KEY env variable set karo."))
                return

            try:
                prompt = (
                    f"User ne yeh kaha: '{text}'\n"
                    "Iska calculation karo aur seedha answer do. "
                    "Number clearly likho."
                )
                payload = json.dumps({
                    "model":    "openrouter/auto",
                    "max_tokens": 80,
                    "messages":   [{"role": "user", "content": prompt}]
                }).encode()

                req = urllib.request.Request(
                    "https://openrouter.ai/api/v1/chat/completions",
                    data=payload,
                    headers={
                        "Authorization": f"Bearer {API_KEY}",
                        "Content-Type":  "application/json",
                        "HTTP-Referer":  "https://localhost",
                    }
                )

                with urllib.request.urlopen(req, timeout=10) as resp:
                    data  = json.loads(resp.read().decode())
                    reply = data['choices'][0]['message']['content'].strip()

                # Extract last number from reply
                nums = re.findall(r'-?\d+\.?\d*', reply)
                if nums:
                    self.current = nums[-1]
                    self.root.after(0, self.update_display)

                self.root.after(0, lambda: self.set_ai_text(f"🤖 {reply}"))
                self.speak(reply)

            # FIX #2: 'http_err' → 'e' — ek hi naam throughout
            except urllib.error.HTTPError as e:
                try:
                    err_body = e.read().decode()
                    err_data = json.loads(err_body)
                    err_msg  = err_data.get('error', {}).get('message', err_body)
                except Exception:
                    err_msg = str(e)
                code = e.code
                print(f"OpenRouter Error {code}: {err_msg}")
                self.root.after(0, lambda: self.set_ai_text(
                    f"❌ API Error {code}:\n{err_msg[:120]}"))

            except urllib.error.URLError as e:
                print(f"Network error: {e.reason}")
                self.root.after(0, lambda: self.set_ai_text(
                    f"❌ Network Error:\n{str(e.reason)[:120]}"))

            except Exception as e:
                print(f"AI error: {e}")
                self.root.after(0, lambda: self.set_ai_text(
                    f"❌ Error: {str(e)[:100]}"))

        threading.Thread(target=_ai, daemon=True).start()

    # ----------------------------------------------------------
    # TEXT-TO-SPEECH  —  FIX #3: har call pe naya engine
    # ----------------------------------------------------------
    def speak(self, text):
        def _speak():
            try:
                # Naya engine banao — pyttsx3 multi-thread safe nahi
                engine = pyttsx3.init()
                engine.setProperty('rate',   150)
                engine.setProperty('volume', 0.9)
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            except Exception as e:
                print(f"TTS error: {e}")
        threading.Thread(target=_speak, daemon=True).start()


# ----------------------------------------------------------
# ENTRY POINT
# ----------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app  = AIVoiceCalculator(root)
    root.mainloop()