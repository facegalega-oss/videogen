# video_editor.py
import os
import glob
import subprocess
import json
import math


class VideoEditor:
    def __init__(self, downloads_dir="downloads", output_dir="output"):
        self.downloads_dir = downloads_dir
        self.output_dir = output_dir

        os.makedirs(self.output_dir, exist_ok=True)

    # =========================
    # Utils
    # =========================
    def run(self, cmd):
        print(f"Executando: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Erro FFmpeg: {result.stderr}")
        return result

    def get_audio_duration(self, media_path):
        """Retorna duração em segundos (float)"""
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "json",
                media_path
            ],
            capture_output=True,
            text=True
        )
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])

    def get_audio_info(self, audio_path):
        """Obtém informações do áudio para normalização"""
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "stream=channels,sample_rate,codec_name",
            "-of", "json",
            audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        data = json.loads(result.stdout)
        
        if "streams" in data and len(data["streams"]) > 0:
            stream = data["streams"][0]
            return {
                "channels": stream.get("channels", 2),
                "sample_rate": stream.get("sample_rate", "44100"),
                "codec": stream.get("codec_name", "mp3")
            }
        return {"channels": 2, "sample_rate": "44100", "codec": "mp3"}

    # =========================
    # 1️⃣ Normalização individual
    # =========================
    def normalize_videos(self, profile="vertical"):
        """Normaliza vídeos para o perfil especificado"""
        norm_dir = os.path.join(self.output_dir, "normalized")
        os.makedirs(norm_dir, exist_ok=True)

        # Configurações baseadas no perfil
        if profile == "vertical":
            width, height = 1080, 1920
        elif profile == "horizontal":
            width, height = 1920, 1080
        elif profile == "square":
            width, height = 1080, 1080
        else:
            width, height = 1080, 1920  # padrão vertical
        
        fps = 30

        normalized_files = []

        videos = sorted(glob.glob(os.path.join(self.downloads_dir, "*.mp4")))
        if not videos:
            raise RuntimeError("Nenhum vídeo encontrado em downloads/")
        
        for idx, video in enumerate(videos):
            out = os.path.join(norm_dir, f"norm_{idx:03d}.mp4")

            cmd = [
                "ffmpeg", "-y",
                "-i", video,
                "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},fps={fps},format=yuv420p",
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "18",  # Melhor qualidade
                "-pix_fmt", "yuv420p",
                "-an",  # Remove áudio original dos vídeos
                out
            ]
            
            self.run(cmd)
            normalized_files.append(out)

        return normalized_files

    # =========================
    # 2️⃣ Concatenação limpa
    # =========================
    def concat_videos(self, normalized_files, output_name="video_concat.mp4"):
        if not normalized_files:
            raise RuntimeError("Nenhum vídeo normalizado para concatenar")

        list_file = os.path.join(self.output_dir, "concat_list.txt")

        with open(list_file, "w", encoding="utf-8") as f:
            for v in normalized_files:
                f.write(f"file '{os.path.abspath(v)}'\n")

        out = os.path.join(self.output_dir, output_name)

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_file,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            out
        ]
        
        self.run(cmd)

        # Limpa arquivo temporário
        if os.path.exists(list_file):
            os.remove(list_file)

        return out

    # =========================
    # 3️⃣ Loop até o tempo do áudio
    # =========================
    def loop_video_to_duration(self, video_path, target_duration, output_name="video_looped.mp4"):
        out = os.path.join(self.output_dir, output_name)

        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", video_path,
            "-t", str(target_duration),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            out
        ]
        
        self.run(cmd)

        return out

    # =========================
    # 4️⃣ Processar narração (normalizar e limpar)
    # =========================
    def processar_narracao(self, narration_audio, output_name="narracao_processada.mp3"):
        """Processa a narração para melhor qualidade"""
        out = os.path.join(self.output_dir, output_name)
        
        # Obter informações do áudio
        audio_info = self.get_audio_info(narration_audio)
        
        # Processar áudio: normalizar, remover ruídos, equalizar
        cmd = [
            "ffmpeg", "-y",
            "-i", narration_audio,
            "-af",
            # Compressão suave + normalização + equalização para voz
            "acompressor=threshold=-30dB:ratio=4:attack=50:release=200,"
            "loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=-16:measured_TP=-1.5:measured_LRA=11,"
            "equalizer=f=1000:t=q:w=100:g=3,"
            "highpass=f=80,lowpass=f=8000,"
            f"aresample={audio_info['sample_rate']},"
            f"aformat=sample_fmts=s16:channel_layouts=stereo",
            "-ar", "44100",
            "-ac", "2",
            "-b:a", "192k",
            out
        ]
        
        self.run(cmd)
        return out

    # =========================
    # 5️⃣ Processar música de fundo
    # =========================
    def processar_musica(self, music_audio, duration, output_name="musica_processada.mp3"):
        """Processa a música de fundo"""
        out = os.path.join(self.output_dir, output_name)
        
        # Obter informações do áudio
        audio_info = self.get_audio_info(music_audio)
        
        # Processar música: volume baixo, fade in/out, equalização
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", music_audio,
            "-t", str(duration),
            "-af",
            # Volume baixo + fade in/out + filtro para não competir com voz
            "volume=0.12,"
            "afade=t=in:st=1:d=2,"
            f"afade=t=out:st={duration-2}:d=2,"
            "equalizer=f=200:t=q:w=50:g=-6,"  # Reduz graves
            "equalizer=f=3000:t=q:w=500:g=-3,"  # Reduz médios-altos
            f"aresample={audio_info['sample_rate']}",
            "-ar", "44100",
            "-ac", "2",
            "-b:a", "128k",  # Bitrate mais baixo para música de fundo
            out
        ]
        
        self.run(cmd)
        return out

    # =========================
    # 6️⃣ Mix áudio apenas com narração
    # =========================
    def mix_audio_sem_musica(self, video_path, narration_audio, duration, output_name="video_final.mp4"):
        out = os.path.join(self.output_dir, output_name)

        # Verifica se os arquivos existem
        for path in [video_path, narration_audio]:
            if not os.path.exists(path):
                raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        # Processar narração primeiro
        narration_processed = self.processar_narracao(narration_audio, "narracao_processed.mp3")
        
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", narration_processed,
            "-map", "0:v",
            "-map", "1:a",
            "-t", str(duration),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            "-pix_fmt", "yuv420p",
            out
        ]
        
        result = self.run(cmd)
        
        # Limpar arquivo temporário
        if os.path.exists(narration_processed):
            os.remove(narration_processed)
            
        return out

    # =========================
    # 7️⃣ Mix áudio (narração + música) - VERSÃO OTIMIZADA
    # =========================
    def mix_audio(self, video_path, narration_audio, music_audio, duration, output_name="video_final.mp4"):
        out = os.path.join(self.output_dir, output_name)

        # Verifica se os arquivos existem
        for path in [video_path, narration_audio, music_audio]:
            if not os.path.exists(path):
                raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        print("Processando áudios...")
        
        # Processar narração
        narration_processed = self.processar_narracao(narration_audio, "narracao_processed.mp3")
        
        # Processar música
        music_processed = self.processar_musica(music_audio, duration, "musica_processed.mp3")
        
        print("Misturando áudios...")
        
        # Mixar os áudios processados
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", narration_processed,
            "-i", music_processed,
            "-filter_complex",
            # Mesclar áudios com prioridade para narração
            "[1:a]volume=1.0[nar];"  # Narração em volume normal
            "[2:a]volume=1.0[mus];"  # Música em volume normal
            "[nar][mus]amix=inputs=2:weights=8 2:duration=longest[aout];"  # Narração 80%, Música 20%
            "[aout]loudnorm=I=-14:TP=-1.0:LRA=11:measured_I=-14:measured_TP=-1.0:measured_LRA=11[finala]",  # Normalização final
            "-map", "0:v",
            "-map", "[finala]",
            "-t", str(duration),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "256k",  # Bitrate mais alto para áudio misturado
            "-ar", "44100",
            "-ac", "2",
            "-shortest",
            "-movflags", "+faststart",
            "-pix_fmt", "yuv420p",
            out
        ]
        
        result = self.run(cmd)
        
        # Limpar arquivos temporários
        temp_files = [narration_processed, music_processed]
        for temp_file in temp_files:
            if os.path.exists(temp_file):
                os.remove(temp_file)
                
        return out

    # =========================
    # 8️⃣ Função simplificada para uso no main
    # =========================
    def criar_video_final(self, video_base, narracao_audio, musica_audio=None, duracao=None, perfil="vertical"):
        """Função simplificada que orquestra todo o processamento"""
        
        if not duracao:
            duracao = self.get_audio_duration(narracao_audio)
        
        if musica_audio and os.path.exists(musica_audio):
            print("Criando vídeo com narração e música de fundo...")
            return self.mix_audio(video_base, narracao_audio, musica_audio, duracao, "video_final.mp4")
        else:
            print("Criando vídeo apenas com narração...")
            return self.mix_audio_sem_musica(video_base, narracao_audio, duracao, "video_final.mp4")



    # =========================
    # 9️⃣ Queimar legenda no vídeo (Windows-safe)
    # =========================
    def queimar_legenda(
        self,
        video_path,
        legenda_srt,
        output_name="video_final_com_legenda.mp4",
        font_size=24,
        bottom_margin=20
    ):
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Vídeo não encontrado: {video_path}")

        if not os.path.exists(legenda_srt):
            raise FileNotFoundError(f"Legenda não encontrada: {legenda_srt}")

        out = os.path.join(self.output_dir, output_name)

        # 🔥 USAR CAMINHO RELATIVO (FUNCIONA NO WINDOWS + FFMPEG)
        legenda_path = os.path.relpath(legenda_srt, start=os.getcwd())
        legenda_path = legenda_path.replace("\\", "/")

        style = (
            f"FontName=Arial,"
            f"FontSize={font_size},"
            f"PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00000000,"
            f"BorderStyle=1,"
            f"Outline=2,"
            f"Shadow=1,"
            f"Alignment=2,"
            f"MarginV={bottom_margin}"
        )

        # style = (
        #     "FontName=Arial,"
        #     "FontSize=16,"
        #     "PrimaryColour=&H00FFFFFF,"
        #     "OutlineColour=&H00000000,"
        #     "BorderStyle=1,"
        #     "Outline=2,"
        #     "Shadow=1,"
        #     "Alignment=5"  # 🔥 CENTRO ABSOLUTO # Esta dando erro
        # )

        vf = f"subtitles=filename={legenda_path}:force_style='{style}'"

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            out
        ]

        result = self.run(cmd)

        if result.returncode != 0:
            raise RuntimeError("Falha ao queimar legenda")

        return out

        