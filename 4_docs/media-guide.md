# Media guide (YouTube, video editing)

- YouTube Downloads: Run via `bbjob.py`: `~/.local/bin/yt-dlp --no-playlist --newline --no-warnings -f 'bv*[height<=1080]+ba/b[height<=1080]' --merge-output-format mp4 -o "$HOME/Videos/YouTube/%(title)s [%(height)sp].%(ext)s" '<URL>'` (add `-x --audio-format mp3` for audio; GUI at `python3 ~/Claude/1_projects/youtube-downloader/yt_downloader.py`).
- Video Editing: MoviePy 2.x in `~/editing-env`, assets in `~/Claude/1_projects/video-editing`. Renders are slow—run via `bbjob.py`. For Kdenlive, generate/edit `.kdenlive` project files directly (never use `pyautogui`).
