# main.py
import os
from deep_translator import GoogleTranslator
from pexels_client import PexelsClient
from video_selector import VideoSelector
from tts_generator import TTSGenerator
from video_editor import VideoEditor
from config import VIDEO_PROFILES, MAX_RESULTS, TTS_VOICE
import subprocess

def escolher_formato():
    print("\nEscolha o formato do vídeo:")
    for i, (k, v) in enumerate(VIDEO_PROFILES.items(), start=1):
        print(f"{i} - {v['label']}")
    
    while True:
        try:
            escolha = int(input("Opção: ")) - 1
            if 0 <= escolha < len(VIDEO_PROFILES):
                return list(VIDEO_PROFILES.keys())[escolha]
            else:
                print(f"Escolha um número entre 1 e {len(VIDEO_PROFILES)}")
        except ValueError:
            print("Por favor, insira um número válido.")


def traduzir(texto):
    try:
        return GoogleTranslator(source="pt", target="en").translate(texto)
    except Exception as e:
        print(f"Erro na tradução: {e}")
        return texto  # Retorna o texto original se falhar

def main():
    print("\n=== PIPELINE AUTOMÁTICO DE VÍDEO ===\n")

    # Entrada de dados
    narracao = input("Texto da narração (PT): ").strip()
    if not narracao:
        print("Texto vazio.")
        return

    palavras = input("Palavras-chave para busca (PT): ").strip()
    if not palavras:
        print("Palavras-chave vazias.")
        return

    perfil = escolher_formato()

    # Escolha do locutor
    print("\nEscolha o locutor:")
    for i, nome in enumerate(TTS_VOICE.keys(), 1):
        print(f"{i} - {nome}")
    
    while True:
        try:
            escolha = int(input("Opção: ")) - 1
            if 0 <= escolha < len(TTS_VOICE):
                voz_escolhida = list(TTS_VOICE.values())[escolha]
                break
            else:
                print(f"Escolha um número entre 1 e {len(TTS_VOICE)}")
        except ValueError:
            print("Por favor, insira um número válido.")

    # Geração do áudio da narração
    print("\nGerando áudio da narração...")
    tts = TTSGenerator()
    audio_path, srt_path = tts.gerar_audio_e_legenda(
        narracao,
        "narracao",
        voz_escolhida
    )
    
    if not audio_path or not os.path.exists(audio_path):
        print("ERRO: Falha ao gerar áudio da narração.")
        return
        
    print(f"Áudio gerado: {audio_path}")
    if srt_path:
        print(f"Legenda gerada: {srt_path}")

    # Tradução das palavras-chave
    palavras_en = traduzir(palavras)
    print(f"\nPalavras-chave traduzidas: {palavras_en}")

    # Busca de vídeos no Pexels
    print(f"\nBuscando vídeos no Pexels com query: {palavras_en}")
    client = PexelsClient()
    selector = VideoSelector()

    try:
        data = client.search_videos(palavras_en, per_page=MAX_RESULTS)
    except Exception as e:
        print(f"Erro na busca de vídeos: {e}")
        return

    videos = selector.filter_by_profile(data.get("videos", []), perfil)

    if not videos:
        print("Nenhum vídeo compatível encontrado.")
        return
    
    print(f"Encontrados {len(videos)} vídeos compatíveis.")

    # Download dos vídeos
    print("\nBaixando vídeos...")
    for i, v in enumerate(videos, 1):
        try:
            print(f"Baixando vídeo {i}/{len(videos)}...")
            selector.download_video(v["url"], f"clip_{i:03d}.mp4")
        except Exception as e:
            print(f"Erro ao baixar vídeo {i}: {e}")

     # Processamento dos vídeos
    print("\n" + "="*50)
    print("PROCESSANDO VÍDEOS E ÁUDIOS")
    print("="*50)
    
    editor = VideoEditor()

    # 1. Normalizar vídeos
    print("\n1. Normalizando vídeos...")
    try:
        normalized_videos = editor.normalize_videos(perfil)        
    except Exception as e:
        print(f"Erro na normalização: {e}")
        return

    # if not normalized_videos:
    #     print("Nenhum vídeo foi normalizado.")
    #     return
    # print(f"✓ {len(normalized_videos)} vídeos normalizados")

    # 2. Concatenar vídeos
    print("\n2. Concatenando vídeos...")
    try:
        concatenated_video = editor.concat_videos(normalized_videos, "video_concat.mp4")
        print(f"✓ Vídeo concatenado: {concatenated_video}")
    except Exception as e:
        print(f"Erro na concatenação: {e}")
        return

    # 3. Obter duração do áudio
    print("\n3. Calculando duração...")
    try:
        duracao = editor.get_audio_duration(audio_path)
        print(f"✓ Duração do áudio: {duracao:.2f} segundos")
    except Exception as e:
        print(f"Erro ao obter duração do áudio: {e}")
        return

    # 4. Fazer loop do vídeo concatenado para a duração do áudio
    print("\n4. Ajustando duração do vídeo...")
    try:
        base_video = editor.loop_video_to_duration(concatenated_video, duracao, "video_base.mp4")
        print(f"✓ Vídeo base criado: {base_video}")
    except Exception as e:
        print(f"Erro ao ajustar duração do vídeo: {e}")
        return

    # 5. Verificar música
    music_path = None
    if os.path.exists("music") and os.path.isdir("music"):
        music_files = [f for f in os.listdir("music") 
                      if f.endswith(('.mp3', '.wav', '.m4a', '.ogg', '.flac')) 
                      and os.path.isfile(os.path.join("music", f))]
        
        if music_files:
            music_files.sort()
            music_path = os.path.join("music", music_files[0])
            print(f"\n✓ Música selecionada: {music_files[0]}")
        else:
            print("\nℹ️ Nenhuma música encontrada. Usando apenas narração.")
    else:
        print("\nℹ️ Pasta 'music' não encontrada. Usando apenas narração.")

    # No final do main.py, substitua a seção de criação do vídeo completo:

    # 6. Criar vídeo completo (com fallback se necessário)
    print("\n" + "="*50)
    print("CRIANDO VÍDEO FINAL")
    print("="*50)
    
    try:
        # Verificar se as legendas foram geradas
        legenda_path = None
        if srt_path and os.path.exists(srt_path):
            # Verificar se o arquivo SRT é válido
            try:
                with open(srt_path, 'r', encoding='utf-8') as f:
                    if f.read(100).strip():  # Verificar se não está vazio
                        legenda_path = srt_path
                        print(f"✓ Legendas disponíveis: {os.path.basename(legenda_path)}")
                    else:
                        print("⚠️ Arquivo de legenda vazio")
            except Exception as e:
                print(f"⚠️ Não foi possível ler arquivo de legenda: {e}")
        else:
            print("ℹ️ Nenhum arquivo de legenda gerado")
        
        # Verificar música
        music_path = None
        if os.path.exists("music") and os.path.isdir("music"):
            music_files = [f for f in os.listdir("music") 
                          if f.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg', '.flac')) 
                          and os.path.isfile(os.path.join("music", f))]
            
            if music_files:
                music_files.sort()
                music_path = os.path.join("music", music_files[0])
                print(f"✓ Música selecionada: {music_files[0]}")
            else:
                print("ℹ️ Nenhuma música encontrada. Usando apenas narração.")
        else:
            print("ℹ️ Pasta 'music' não encontrada. Usando apenas narração.")
        
        # Criar vídeo usando a função principal
        final_video = editor.criar_video_final(
            video_base=base_video,
            narracao_audio=audio_path,
            # srt_path=legenda_path,
            musica_audio=music_path,
            duracao=duracao,
            perfil=perfil
        )
        
        # Verificar resultado
        if os.path.exists(final_video):
            tamanho_mb = os.path.getsize(final_video) / (1024 * 1024)
            duracao_final = editor.get_audio_duration(final_video)
            
            print(f"\n✅ VÍDEO FINAL GERADO COM SUCESSO!")
            print(f"📍 Local: {os.path.abspath(final_video)}")
            print(f"⏱️ Duração: {duracao_final:.1f} segundos")
            print(f"📦 Tamanho: {tamanho_mb:.1f} MB")
            
            # # Oferecer para abrir o vídeo
            # try:
            #     abrir = input("\nDeseja abrir o vídeo? (s/n): ").strip().lower()
            #     if abrir == 's':
            #         if os.name == 'nt':  # Windows
            #             os.startfile(os.path.abspath(final_video))
            #         elif os.name == 'posix':  # Mac/Linux
            #             subprocess.run(['open', os.path.abspath(final_video)] if sys.platform == 'darwin' 
            #                          else ['xdg-open', os.path.abspath(final_video)])
            #         print("Vídeo aberto!")
            # except:
            #     print("Não foi possível abrir o vídeo automaticamente.")
            
        else:
            print("❌ O vídeo final não foi criado corretamente.")
            
    except Exception as e:
        print(f"\n❌ ERRO CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        
        # Tentar criar um vídeo simples como último recurso
        print("\nTentando criar vídeo simplificado como fallback...")
        try:
            # Criar vídeo básico sem legendas
            cmd_fallback = [
                "ffmpeg", "-y",
                "-i", base_video,
                "-i", audio_path,
                "-map", "0:v",
                "-map", "1:a",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                "output/video_fallback.mp4"
            ]
            
            subprocess.run(cmd_fallback, capture_output=True)
            
            if os.path.exists("output/video_fallback.mp4"):
                print("✅ Vídeo de fallback criado: output/video_fallback.mp4")
                final_video = "output/video_fallback.mp4"
            else:
                print("❌ Fallback também falhou.")
        except Exception as e2:
            print(f"❌ Fallback falhou: {e2}")
    
    # Verificar se o arquivo final foi criado
    if os.path.exists(final_video):

        editor = VideoEditor()

        video_com_audio = final_video
        legenda = "tts/narracao.srt"

        video_final_legenda = editor.queimar_legenda(
            video_com_audio,
            legenda,
            output_name="video_final_com_legenda.mp4"
        )


        tamanho = os.path.getsize(video_final_legenda) / (1024*1024)  # MB
        print(f"Tamanho do arquivo: {tamanho:.2f} MB")
    else:
        print("AVISO: Arquivo final não foi criado.")

if __name__ == "__main__":
    main()