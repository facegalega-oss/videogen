# tts_generator.py
import os
import asyncio
import edge_tts
import pysrt
import subprocess
from config import TTS_DIR, TTS_VOICE

os.makedirs(TTS_DIR, exist_ok=True)

class TTSGenerator:

    async def gerar_audio(self, texto, audio_path, voice):
        try:
            communicate = edge_tts.Communicate(texto, voice)
            await communicate.save(audio_path)
            return True
        except Exception as e:
            print(f"Erro ao gerar áudio com Edge TTS: {e}")
            return False

    def get_audio_duration(self, audio_path):
        """Retorna duração do áudio em segundos"""
        try:
            result = subprocess.run([
                "ffprobe", "-i", audio_path,
                "-show_entries", "format=duration",
                "-v", "quiet",
                "-of", "csv=p=0"
            ], capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except Exception as e:
            print(f"Erro ao obter duração do áudio: {e}")
            return 0.0

    def gerar_audio_e_legenda(self, texto, base_name, voice):
        audio_path = os.path.join(TTS_DIR, f"{base_name}.mp3")
        srt_path = os.path.join(TTS_DIR, f"{base_name}.srt")

        print(f"Gerando áudio com voz: {voice}")
        # print(f"Gerando áudio com voz: {TTS_VOICE[]}") # tenho que saber como buscar a key referente ao voice
        
        # Gerar áudio
        try:
            asyncio.run(self.gerar_audio(texto, audio_path, voice))
            print("Simulado com sucesso!")
        except Exception as e:
            print(f"Erro na geração de áudio: {e}")
            return None, None

        # Verificar se o áudio foi gerado
        if not os.path.exists(audio_path):
            print("Erro: Áudio não foi gerado.")
            return None, None

        # Obter duração total do áudio
        duracao_total = self.get_audio_duration(audio_path)
        if duracao_total <= 0:
            print("Erro: Duração do áudio inválida.")
            return audio_path, None

        # Gerar legendas
        try:
            # Dividir em frases (considerando pontuação)
            frases = []
            frase_atual = ""
            
            for char in texto:
                frase_atual += char
                if char in ',.!?':
                    frases.append(frase_atual.strip())
                    frase_atual = ""
            
            # Adicionar última frase se não terminou com pontuação
            if frase_atual.strip():
                frases.append(frase_atual.strip())
            
            # Remover frases vazias
            frases = [f for f in frases if f]
            
            if not frases:
                frases = [texto]
            
            # Calcular proporção de cada frase
            total_caracteres = sum(len(f) for f in frases)
            
            # Criar arquivo de legendas
            subs = pysrt.SubRipFile()
            tempo_acumulado = 0.0
            
            for idx, frase in enumerate(frases, 1):
                proporcao = len(frase) / total_caracteres if total_caracteres > 0 else 1/len(frases)
                duracao_frase = duracao_total * proporcao
                
                # Garantir que a última frase termine no tempo total
                if idx == len(frases):
                    duracao_frase = duracao_total - tempo_acumulado
                
                start_seconds = tempo_acumulado
                end_seconds = tempo_acumulado + duracao_frase
                
                # Converter para formato SRT
                start_time = pysrt.SubRipTime(seconds=start_seconds)
                end_time = pysrt.SubRipTime(seconds=end_seconds)
                
                subs.append(
                    pysrt.SubRipItem(
                        index=idx,
                        start=start_time,
                        end=end_time,
                        text=frase
                    )
                )
                
                tempo_acumulado += duracao_frase
            
            # Salvar legendas
            subs.save(srt_path, encoding='utf-8')
            print(f"Legenda gerada: {srt_path}")
            
        except Exception as e:
            print(f"Erro ao gerar legendas: {e}")
            srt_path = None

        return audio_path, srt_path