# create_dirs.py
import os

dirs = ["downloads", "output", "tts", "music", "output/normalized"]

for dir_path in dirs:
    os.makedirs(dir_path, exist_ok=True)
    print(f"Criado diretório: {dir_path}")

# Adicionar um arquivo de música de exemplo na pasta music
# ou deixar vazio para usar apenas narração