import pygame
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import os
import random
from mutagen.mp3 import MP3
import math

class FuturisticMP3Player:
    def __init__(self, root):
        self.root = root
        self.root.title("Dub Music Player")
        self.root.geometry("500x700")
        self.root.configure(bg='#0a0a0a')
        self.root.resizable(False, False)
        
        # Pygame mixer init
        pygame.mixer.init()
        
        # Variables
        self.playlist = []
        self.current_index = 0
        self.is_playing = False
        self.is_paused = False
        self.current_time = 0
        self.total_duration = 0
        self.play_mode = "navbat"
        self.volume = 0.7
        self.is_seeking = False
        
        # Setup UI
        self.setup_ui()
        self.update_progress()
        
        # Keyboard shortcuts
        self.root.bind('<space>', lambda e: self.play_pause())
        self.root.bind('<Right>', lambda e: self.next_song())
        self.root.bind('<Left>', lambda e: self.prev_song())
        
    def setup_ui(self):
        # Main container
        main_frame = tk.Frame(self.root, bg='#0a0a0a')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Song info section
        info_frame = tk.Frame(main_frame, bg='#0a0a0a')
        info_frame.pack(fill='x', pady=(0, 20))
        
        # Song title
        self.song_title = tk.Label(info_frame, text="Dub Music Player", 
                                  font=('Arial', 20, 'bold'),
                                  fg='#ffffff', bg='#0a0a0a')
        self.song_title.pack(anchor='w')
        
        # Artist name
        self.artist_name = tk.Label(info_frame, text="Choose your music", 
                                   font=('Arial', 12),
                                   fg='#666666', bg='#0a0a0a')
        self.artist_name.pack(anchor='w', pady=(5, 0))
        
        # Album art placeholder (circular)
        art_frame = tk.Frame(main_frame, bg='#1a1a2e', width=200, height=200)
        art_frame.pack(pady=20)
        art_frame.pack_propagate(False)
        
        # Music note icon
        icon_label = tk.Label(art_frame, text="🎵", font=('Arial', 60),
                             fg='#00f0ff', bg='#1a1a2e')
        icon_label.pack(expand=True)
        
        # Time section
        time_frame = tk.Frame(main_frame, bg='#0a0a0a')
        time_frame.pack(fill='x', pady=(10, 5))
        
        self.current_time_label = tk.Label(time_frame, text="0:34", 
                                          font=('Arial', 12),
                                          fg='#666666', bg='#0a0a0a')
        self.current_time_label.pack(side='left')
        
        self.total_time_label = tk.Label(time_frame, text="4:02", 
                                        font=('Arial', 12),
                                        fg='#666666', bg='#0a0a0a')
        self.total_time_label.pack(side='right')
        
        # Progress bar
        progress_frame = tk.Frame(main_frame, bg='#0a0a0a')
        progress_frame.pack(fill='x', pady=(0, 15))
        
        self.progress = ttk.Scale(progress_frame, from_=0, to=100, 
                                 orient='horizontal',
                                 style='Custom.Horizontal.TScale')
        self.progress.pack(fill='x')
        
        # Style the progress bar
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Custom.Horizontal.TScale", 
                       background='#0a0a0a',
                       troughcolor='#2a2a3e',
                       slidercolor='#00f0ff',
                       sliderlength=15)
        
        self.progress.bind('<ButtonPress-1>', self.on_seek_start)
        self.progress.bind('<ButtonRelease-1>', self.on_seek_end)
        
        # Control buttons
        control_frame = tk.Frame(main_frame, bg='#0a0a0a')
        control_frame.pack(pady=20)
        
        # Previous button
        self.prev_btn = tk.Button(control_frame, text="⏮", 
                                 font=('Arial', 16),
                                 bg='#0a0a0a', fg='#ffffff',
                                 bd=0, activebackground='#0a0a0a',
                                 activeforeground='#00f0ff',
                                 command=self.prev_song)
        self.prev_btn.pack(side='left', padx=15)
        
        # Play/Pause button (bigger)
        self.play_btn = tk.Button(control_frame, text="▶️", 
                                 font=('Arial', 24),
                                 bg='#0a0a0a', fg='#00f0ff',
                                 bd=0, activebackground='#0a0a0a',
                                 activeforeground='#00ff9d',
                                 command=self.play_pause)
        self.play_btn.pack(side='left', padx=20)
        
        # Next button
        self.next_btn = tk.Button(control_frame, text="⏭", 
                                 font=('Arial', 16),
                                 bg='#0a0a0a', fg='#ffffff',
                                 bd=0, activebackground='#0a0a0a',
                                 activeforeground='#00f0ff',
                                 command=self.next_song)
        self.next_btn.pack(side='left', padx=15)
        
        # Mode buttons
        mode_frame = tk.Frame(main_frame, bg='#0a0a0a')
        mode_frame.pack(pady=10)
        
        self.mode_var = tk.StringVar(value="navbat")
        modes = [
            ("🔁", "takroriy"),
            ("🔂", "navbat"),
            ("🎲", "random")
        ]
        
        for text, value in modes:
            rb = tk.Radiobutton(mode_frame, text=text, variable=self.mode_var,
                              value=value, bg='#0a0a0a', fg='#666666',
                              selectcolor='#0a0a0a', font=('Arial', 14),
                              activebackground='#0a0a0a',
                              command=self.change_mode)
            rb.pack(side='left', padx=15)
        
        # EQ, Bass, Virtual, Volume section
        effects_frame = tk.Frame(main_frame, bg='#0a0a0a')
        effects_frame.pack(fill='x', pady=(10, 5))
        
        # EQ
        eq_frame = tk.Frame(effects_frame, bg='#0a0a0a')
        eq_frame.pack(side='left', expand=True)
        
        tk.Label(eq_frame, text="EQ", font=('Arial', 10),
                fg='#666666', bg='#0a0a0a').pack()
        
        self.eq_scale = ttk.Scale(eq_frame, from_=0, to=100,
                                 orient='horizontal', length=60)
        self.eq_scale.pack()
        
        # BASS
        bass_frame = tk.Frame(effects_frame, bg='#0a0a0a')
        bass_frame.pack(side='left', expand=True)
        
        tk.Label(bass_frame, text="BASS", font=('Arial', 10),
                fg='#666666', bg='#0a0a0a').pack()
        
        self.bass_scale = ttk.Scale(bass_frame, from_=0, to=100,
                                   orient='horizontal', length=60)
        self.bass_scale.pack()
        
        # VIRT
        virt_frame = tk.Frame(effects_frame, bg='#0a0a0a')
        virt_frame.pack(side='left', expand=True)
        
        tk.Label(virt_frame, text="VIRT", font=('Arial', 10),
                fg='#666666', bg='#0a0a0a').pack()
        
        self.virt_scale = ttk.Scale(virt_frame, from_=0, to=100,
                                   orient='horizontal', length=60)
        self.virt_scale.pack()
        
        # VOLUME
        vol_frame = tk.Frame(effects_frame, bg='#0a0a0a')
        vol_frame.pack(side='left', expand=True)
        
        tk.Label(vol_frame, text="VOLUME", font=('Arial', 10),
                fg='#666666', bg='#0a0a0a').pack()
        
        self.volume_scale = ttk.Scale(vol_frame, from_=0, to=100,
                                     orient='horizontal', length=60,
                                     command=self.change_volume)
        self.volume_scale.set(70)
        self.volume_scale.pack()
        
        # Volume value
        self.volume_label = tk.Label(vol_frame, text="15", 
                                    font=('Arial', 10),
                                    fg='#00f0ff', bg='#0a0a0a')
        self.volume_label.pack()
        
        # Add songs button
        add_btn = tk.Button(main_frame, text="📁 Add Songs", 
                           font=('Arial', 12),
                           bg='#1a1a2e', fg='#ffffff',
                           bd=0, padx=20, pady=10,
                           activebackground='#00f0ff',
                           activeforeground='#000000',
                           command=self.add_songs)
        add_btn.pack(pady=15)
        
        # Playlist
        playlist_frame = tk.Frame(main_frame, bg='#1a1a2e')
        playlist_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        playlist_label = tk.Label(playlist_frame, text="PLAYLIST", 
                                 font=('Arial', 10, 'bold'),
                                 fg='#666666', bg='#1a1a2e')
        playlist_label.pack(anchor='w', padx=10, pady=5)
        
        scrollbar = tk.Scrollbar(playlist_frame, bg='#1a1a2e')
        scrollbar.pack(side='right', fill='y')
        
        self.playlist_box = tk.Listbox(playlist_frame,
                                      bg='#1a1a2e',
                                      fg='#cccccc',
                                      selectbackground='#00f0ff',
                                      selectforeground='#000000',
                                      font=('Arial', 10),
                                      height=5,
                                      yscrollcommand=scrollbar.set,
                                      bd=0,
                                      highlightthickness=0)
        self.playlist_box.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        scrollbar.config(command=self.playlist_box.yview)
        
        self.playlist_box.bind('<Double-Button-1>', lambda e: self.play_selected())
        
        # Status
        self.status = tk.Label(main_frame, text="Ready", 
                              font=('Arial', 9),
                              fg='#666666', bg='#0a0a0a')
        self.status.pack(pady=5)
        
    def add_songs(self):
        files = filedialog.askopenfilenames(
            title="Select MP3 files",
            filetypes=[("MP3 files", "*.mp3"), ("All files", "*.*")]
        )
        for file in files:
            if file not in self.playlist:
                self.playlist.append(file)
                self.playlist_box.insert(tk.END, os.path.basename(file))
        if files:
            self.status.config(text=f"Added {len(files)} songs")
            if len(self.playlist) > 0 and not self.is_playing:
                self.current_index = 0
                
    def play_selected(self):
        if self.playlist:
            selection = self.playlist_box.curselection()
            if selection:
                self.current_index = selection[0]
                self.play_song(self.current_index)
    
    def play_song(self, index):
        if 0 <= index < len(self.playlist):
            try:
                song_path = self.playlist[index]
                pygame.mixer.music.stop()
                pygame.mixer.music.load(song_path)
                pygame.mixer.music.play()
                pygame.mixer.music.set_volume(self.volume)
                self.is_playing = True
                self.is_paused = False
                self.play_btn.config(text="⏸")
                
                audio = MP3(song_path)
                self.total_duration = audio.info.length
                self.total_time_label.config(text=self.format_time(self.total_duration))
                self.progress.config(to=self.total_duration)
                self.progress.set(0)
                
                song_name = os.path.basename(song_path)
                self.song_title.config(text=song_name)
                self.artist_name.config(text="Unknown Artist")
                self.status.config(text=f"Playing: {song_name}")
                
                self.playlist_box.selection_clear(0, tk.END)
                self.playlist_box.selection_set(index)
                self.playlist_box.see(index)
                
                self.current_time = 0
                self.current_time_label.config(text="0:00")
                
            except Exception as e:
                messagebox.showerror("Error", f"Cannot play song:\n{str(e)}")
                self.status.config(text=f"Error: {str(e)}")
    
    def play_pause(self):
        if not self.playlist:
            messagebox.showinfo("Info", "Please add some songs first!")
            return
            
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.play_btn.config(text="▶️")
            self.status.config(text="⏸ Paused")
        elif self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.play_btn.config(text="⏸")
            self.status.config(text="▶️ Playing")
        else:
            self.play_song(self.current_index)
    
    def next_song(self):
        if not self.playlist:
            return
        if self.play_mode == "random":
            self.current_index = random.randint(0, len(self.playlist) - 1)
        else:
            self.current_index = (self.current_index + 1) % len(self.playlist)
        self.play_song(self.current_index)
    
    def prev_song(self):
        if not self.playlist:
            return
        if self.play_mode == "random":
            self.current_index = random.randint(0, len(self.playlist) - 1)
        else:
            self.current_index = (self.current_index - 1) % len(self.playlist)
        self.play_song(self.current_index)
    
    def on_seek_start(self, event):
        self.is_seeking = True
    
    def on_seek_end(self, event):
        self.is_seeking = False
        value = self.progress.get()
        if self.is_playing and not self.is_paused:
            try:
                seek_time = float(value)
                if 0 <= seek_time <= self.total_duration:
                    pygame.mixer.music.play(start=seek_time)
                    self.current_time = seek_time
                    self.current_time_label.config(text=self.format_time(seek_time))
            except:
                pass
    
    def change_volume(self, value):
        self.volume = float(value) / 100
        pygame.mixer.music.set_volume(self.volume)
        self.volume_label.config(text=str(int(float(value))))
    
    def change_mode(self):
        self.play_mode = self.mode_var.get()
        mode_names = {
            'takroriy': '🔁 Repeat mode',
            'navbat': '🔂 Sequential mode',
            'random': '🎲 Random mode'
        }
        self.status.config(text=f"🎯 {mode_names[self.play_mode]}")
    
    def update_progress(self):
        if self.is_playing and not self.is_paused and not self.is_seeking:
            try:
                pos = pygame.mixer.music.get_pos()
                if pos != -1:
                    self.current_time = pos / 1000.0
                    self.current_time_label.config(text=self.format_time(self.current_time))
                    if self.total_duration > 0:
                        self.progress.set(self.current_time)
            except:
                pass
            
            try:
                if not pygame.mixer.music.get_busy() and self.is_playing:
                    self.song_ended()
            except:
                pass
        
        self.root.after(100, self.update_progress)
    
    def song_ended(self):
        self.is_playing = False
        self.play_btn.config(text="▶️")
        self.progress.set(0)
        self.current_time_label.config(text="0:00")
        
        if self.playlist:
            if self.play_mode == "takroriy":
                self.play_song(self.current_index)
            elif self.play_mode == "random":
                self.current_index = random.randint(0, len(self.playlist) - 1)
                self.play_song(self.current_index)
            else:
                self.next_song()
    
    def format_time(self, seconds):
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes}:{seconds:02d}"
    
    def on_closing(self):
        pygame.mixer.music.stop()
        self.root.destroy()

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = FuturisticMP3Player(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()