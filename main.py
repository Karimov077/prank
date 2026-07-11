import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pygame
import os
import threading
import time
from mutagen.mp3 import MP3
from mutagen import File

class MusicPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("🎵 MP3 Player")
        self.root.geometry("600x700")
        self.root.configure(bg='#1a1a1a')
        self.root.resizable(False, False)
        
        # Pygame mixer
        pygame.mixer.init()
        
        # O'zgaruvchilar
        self.current_song = None
        self.is_playing = False
        self.is_paused = False
        self.song_length = 0
        self.current_position = 0
        self.playlist = []
        self.current_index = -1
        self.volume = 0.5
        
        # Dark dizayn
        self.colors = {
            'bg': '#1a1a1a',
            'frame': '#2d2d2d',
            'button': '#3d3d3d',
            'button_hover': '#4d4d4d',
            'text': '#e0e0e0',
            'accent': '#6c5ce7',
            'progress': '#6c5ce7',
            'progress_bg': '#3d3d3d'
        }
        
        self.setup_ui()
        self.load_playlist()
        
    def setup_ui(self):
        # Asosiy frame
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Sarlavha
        title_label = tk.Label(
            main_frame,
            text="🎵 MP3 Player",
            font=('Arial', 24, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg']
        )
        title_label.pack(pady=(0, 20))
        
        # Hozirgi qo'shiq
        self.song_label = tk.Label(
            main_frame,
            text="Hech qanday qo'shiq tanlanmagan",
            font=('Arial', 14),
            fg=self.colors['text'],
            bg=self.colors['bg'],
            wraplength=500
        )
        self.song_label.pack(pady=10)
        
        # Vaqt
        time_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        time_frame.pack(fill=tk.X, pady=5)
        
        self.current_time_label = tk.Label(
            time_frame,
            text="00:00",
            font=('Arial', 10),
            fg=self.colors['text'],
            bg=self.colors['bg']
        )
        self.current_time_label.pack(side=tk.LEFT)
        
        self.total_time_label = tk.Label(
            time_frame,
            text="00:00",
            font=('Arial', 10),
            fg=self.colors['text'],
            bg=self.colors['bg']
        )
        self.total_time_label.pack(side=tk.RIGHT)
        
        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame,
            length=500,
            mode='determinate',
            style="TProgressbar"
        )
        self.progress.pack(pady=5)
        
        # Tugmalar
        button_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        button_frame.pack(pady=20)
        
        # Tugma stilini sozlash
        button_style = {
            'font': ('Arial', 14),
            'bg': self.colors['button'],
            'fg': self.colors['text'],
            'activebackground': self.colors['button_hover'],
            'activeforeground': self.colors['text'],
            'borderwidth': 0,
            'padx': 15,
            'pady': 10,
            'cursor': 'hand2'
        }
        
        self.prev_btn = tk.Button(
            button_frame,
            text="⏮️",
            command=self.previous_song,
            **button_style
        )
        self.prev_btn.grid(row=0, column=0, padx=5)
        
        self.play_btn = tk.Button(
            button_frame,
            text="▶️",
            command=self.play_pause,
            **button_style
        )
        self.play_btn.grid(row=0, column=1, padx=5)
        
        self.stop_btn = tk.Button(
            button_frame,
            text="⏹️",
            command=self.stop_song,
            **button_style
        )
        self.stop_btn.grid(row=0, column=2, padx=5)
        
        self.next_btn = tk.Button(
            button_frame,
            text="⏭️",
            command=self.next_song,
            **button_style
        )
        self.next_btn.grid(row=0, column=3, padx=5)
        
        # Ovoz balandligi
        volume_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        volume_frame.pack(pady=10)
        
        volume_label = tk.Label(
            volume_frame,
            text="🔊",
            font=('Arial', 14),
            fg=self.colors['text'],
            bg=self.colors['bg']
        )
        volume_label.pack(side=tk.LEFT, padx=5)
        
        self.volume_slider = ttk.Scale(
            volume_frame,
            from_=0,
            to=1,
            orient='horizontal',
            length=200,
            value=self.volume,
            command=self.change_volume
        )
        self.volume_slider.pack(side=tk.LEFT, padx=5)
        
        self.volume_label = tk.Label(
            volume_frame,
            text="50%",
            font=('Arial', 10),
            fg=self.colors['text'],
            bg=self.colors['bg']
        )
        self.volume_label.pack(side=tk.LEFT, padx=5)
        
        # Playlist tugmalari
        playlist_btn_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        playlist_btn_frame.pack(pady=10)
        
        load_btn = tk.Button(
            playlist_btn_frame,
            text="📂 Papka yuklash",
            command=self.load_folder,
            bg=self.colors['button'],
            fg=self.colors['text'],
            activebackground=self.colors['button_hover'],
            activeforeground=self.colors['text'],
            borderwidth=0,
            padx=20,
            pady=10,
            cursor='hand2'
        )
        load_btn.pack(side=tk.LEFT, padx=5)
        
        clear_btn = tk.Button(
            playlist_btn_frame,
            text="🗑️ Playlistni tozalash",
            command=self.clear_playlist,
            bg=self.colors['button'],
            fg=self.colors['text'],
            activebackground=self.colors['button_hover'],
            activeforeground=self.colors['text'],
            borderwidth=0,
            padx=20,
            pady=10,
            cursor='hand2'
        )
        clear_btn.pack(side=tk.LEFT, padx=5)
        
        # Playlist
        playlist_frame = tk.Frame(main_frame, bg=self.colors['frame'])
        playlist_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        playlist_title = tk.Label(
            playlist_frame,
            text="📃 Playlist",
            font=('Arial', 12, 'bold'),
            fg=self.colors['text'],
            bg=self.colors['frame']
        )
        playlist_title.pack(pady=5)
        
        # Playlist listbox
        self.playlist_listbox = tk.Listbox(
            playlist_frame,
            bg=self.colors['frame'],
            fg=self.colors['text'],
            selectbackground=self.colors['accent'],
            selectforeground='white',
            font=('Arial', 10),
            height=10,
            borderwidth=0,
            highlightthickness=0
        )
        self.playlist_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.playlist_listbox.bind('<Double-Button-1>', self.play_selected)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(
            playlist_frame,
            orient='vertical',
            command=self.playlist_listbox.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.playlist_listbox.config(yscrollcommand=scrollbar.set)
        
    def load_playlist(self):
        # Agar papkada MP3 fayllar bo'lsa yuklaydi
        if os.path.exists('playlist.txt'):
            try:
                with open('playlist.txt', 'r', encoding='utf-8') as f:
                    for line in f:
                        file_path = line.strip()
                        if os.path.exists(file_path):
                            self.playlist.append(file_path)
                            self.playlist_listbox.insert(tk.END, os.path.basename(file_path))
            except:
                pass
    
    def load_folder(self):
        folder = filedialog.askdirectory(title="MP3 fayllar papkasini tanlang")
        if folder:
            mp3_files = []
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if file.lower().endswith('.mp3'):
                        full_path = os.path.join(root, file)
                        mp3_files.append(full_path)
            
            if mp3_files:
                self.playlist = mp3_files
                self.playlist_listbox.delete(0, tk.END)
                for file in mp3_files:
                    self.playlist_listbox.insert(tk.END, os.path.basename(file))
                
                # Playlistni saqlash
                with open('playlist.txt', 'w', encoding='utf-8') as f:
                    for file in mp3_files:
                        f.write(file + '\n')
                
                messagebox.showinfo("Muvaffaqiyat", f"{len(mp3_files)} ta MP3 fayl yuklandi")
                self.current_index = 0
                self.play_song(0)
            else:
                messagebox.showwarning("Diqqat", "Bu papkada MP3 fayllar topilmadi")
    
    def clear_playlist(self):
        self.playlist = []
        self.playlist_listbox.delete(0, tk.END)
        self.current_index = -1
        self.song_label.config(text="Hech qanday qo'shiq tanlanmagan")
        if os.path.exists('playlist.txt'):
            os.remove('playlist.txt')
    
    def play_selected(self, event):
        selection = self.playlist_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(self.playlist):
                self.play_song(index)
    
    def play_song(self, index):
        try:
            if 0 <= index < len(self.playlist):
                self.current_index = index
                self.current_song = self.playlist[index]
                
                # Qo'shiq vaqtini olish
                audio = MP3(self.current_song)
                self.song_length = audio.info.length
                self.progress['maximum'] = self.song_length
                
                # Vaqtni ko'rsatish
                self.total_time_label.config(text=self.format_time(self.song_length))
                
                # Qo'shiq nomini ko'rsatish
                song_name = os.path.basename(self.current_song)
                self.song_label.config(text=f"🎵 {song_name}")
                
                # Playlistda highlight
                self.playlist_listbox.selection_clear(0, tk.END)
                self.playlist_listbox.selection_set(index)
                self.playlist_listbox.see(index)
                
                # Qo'shiqni o'ynatish
                pygame.mixer.music.load(self.current_song)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                self.is_playing = True
                self.is_paused = False
                self.play_btn.config(text="⏸️")
                
                # Vaqtni yangilash
                self.update_progress()
        except Exception as e:
            messagebox.showerror("Xatolik", f"Qo'shiqni o'ynatishda xatolik:\n{str(e)}")
    
    def play_pause(self):
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.play_btn.config(text="▶️")
        elif self.is_playing and self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.play_btn.config(text="⏸️")
        elif not self.is_playing and self.playlist:
            self.play_song(self.current_index if self.current_index >= 0 else 0)
    
    def stop_song(self):
        if self.is_playing:
            pygame.mixer.music.stop()
            self.is_playing = False
            self.is_paused = False
            self.current_position = 0
            self.progress['value'] = 0
            self.current_time_label.config(text="00:00")
            self.play_btn.config(text="▶️")
            self.song_label.config(text="To'xtatildi")
    
    def next_song(self):
        if self.playlist and self.current_index < len(self.playlist) - 1:
            self.play_song(self.current_index + 1)
        elif self.playlist:
            self.play_song(0)
    
    def previous_song(self):
        if self.playlist and self.current_index > 0:
            self.play_song(self.current_index - 1)
        elif self.playlist:
            self.play_song(len(self.playlist) - 1)
    
    def change_volume(self, value):
        self.volume = float(value)
        pygame.mixer.music.set_volume(self.volume)
        self.volume_label.config(text=f"{int(self.volume * 100)}%")
    
    def update_progress(self):
        if self.is_playing and not self.is_paused:
            try:
                current_pos = pygame.mixer.music.get_pos() / 1000
                if current_pos > 0:
                    self.progress['value'] = current_pos
                    self.current_time_label.config(text=self.format_time(current_pos))
                    
                    # Qo'shiq tugaganligini tekshirish
                    if current_pos >= self.song_length - 0.5:
                        self.next_song()
            except:
                pass
        self.root.after(1000, self.update_progress)
    
    def format_time(self, seconds):
        if seconds < 0:
            seconds = 0
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"

# Progress bar stili
style = ttk.Style()
style.theme_use('clam')
style.configure("TProgressbar", background='#6c5ce7', troughcolor='#3d3d3d', bordercolor='#1a1a1a')

if __name__ == "__main__":
    root = tk.Tk()
    app = MusicPlayer(root)
    root.mainloop()