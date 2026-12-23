"""Textos da interface em português e inglês. Curtos de propósito."""
import locale

TEXTOS = {
    # abas e estados
    "ouvir": ("Ouvir", "Listen"), "falar": ("Falar", "Speak"), "historico": ("Histórico", "History"),
    "visual": ("Visual", "Look"), "ajustes": ("Ajustes", "Settings"),
    "pausar": ("Pausar", "Pause"), "continuar": ("Continuar", "Resume"), "encerrar": ("Encerrar", "Quit"),
    "st_ouvindo": ("Ouvindo", "Listening"), "st_pausado": ("Pausado", "Paused"),
    "st_abra": ("Abra o VRChat", "Open VRChat"), "st_carregando": ("Preparando", "Getting ready"),
    "st_baixando": ("Baixando", "Downloading"), "st_modelo": ("Falta baixar a voz", "Voice download needed"),
    "st_erro": ("Não consegui ouvir o VRChat", "Can't hear VRChat"),
    "st_erro_modelo": ("O reconhecimento não abriu", "Speech recognition didn't start"),
    "tente_leve": ("Experimente o modo Leve em Ajustes", "Try Light mode in Settings"),
    "vazio_ouvir": ("As falas aparecem aqui", "Speech shows up here"),
    "arraste": ("Arraste para onde quiser", "Drag me anywhere"),
    # idiomas
    "eles_falam": ("Eles falam", "They speak"), "voce_le": ("Você lê", "You read"),
    "voce_fala": ("Você fala", "You speak"), "eles_leem": ("Eles leem", "They read"),
    "automatico": ("Qualquer idioma", "Any language"), "buscar": ("Buscar", "Search"),
    "outro_idioma": ("Outro idioma", "Another language"),
    # caminho da voz
    "entender": ("Entender a fala", "Understand speech"), "traduzir": ("Traduzir", "Translate"),
    "no_pc": ("No seu PC", "On your PC"), "gratis": ("Grátis", "Free"),
    "d_pc": ("A voz não sai do computador", "Voices stay on this computer"),
    "d_eleven": ("Entende melhor sotaque. A voz vai para a ElevenLabs",
                 "Better with accents. Voices are sent to ElevenLabs"),
    "d_google": ("Direto e literal", "Quick and literal"),
    "d_ia": ("Entende gírias e o assunto da conversa", "Gets slang and follows the conversation"),
    "restam_cr": ("restam {} créditos", "{} credits left"), "restam_us": ("restam US$ {}", "US$ {} left"),
    "p_errada": ("Chave recusada. Usando o grátis", "Key rejected. Using free mode"),
    "p_saldo": ("Sem crédito. Usando o grátis", "Out of credit. Using free mode"),
    "p_falha": ("Sem resposta agora. Usando o grátis", "No answer right now. Using free mode"),
    "trocar_chave": ("Chave", "Key"),
    # ligar uma chave
    "ligar_elevenlabs": ("Entender melhor quem tem sotaque", "Understand accents better"),
    "ligar_openrouter": ("Traduzir como gente fala", "Translate the way people talk"),
    "voz_vai": ("Voz", "Voice"), "custo": ("Custo", "Cost"), "conta": ("Conta", "Account"),
    "e_custo": ("cerca de US$ 0,20 por hora de fala", "about US$ 0.20 per hour of speech"),
    "o_custo": ("cerca de US$ 0,08 a cada mil frases", "about US$ 0.08 per thousand lines"),
    "e_voz": ("a das pessoas ao redor vai para a ElevenLabs", "people around you are sent to ElevenLabs"),
    "o_voz": ("não é enviada, só o texto", "is not sent, only the text"),
    "passo1": ("Crie uma chave no site", "Create a key on the site"),
    "passo1_e": ("Libere só “Speech to Text”", "Allow only “Speech to Text”"),
    "passo1_o": ("Coloque um pouco de saldo na conta", "Add a little credit to your account"),
    "passo2": ("Cole a chave aqui", "Paste the key here"),
    "abrir_site": ("Abrir o site", "Open the site"), "colar": ("Colar", "Paste"),
    "conferindo": ("Conferindo…", "Checking…"), "ligada": ("Ligada e funcionando", "Connected and working"),
    "k_formato": ("Isso não parece uma chave da {}", "That doesn't look like a {} key"),
    "k_errada": ("A {} recusou essa chave. Copie de novo", "{} rejected this key. Copy it again"),
    "k_permissao": ("Falta liberar “Speech to Text” nessa chave", "This key needs “Speech to Text” access"),
    "k_sem_saldo": ("A chave funciona, mas está sem saldo", "The key works but has no credit"),
    "k_sem_rede": ("Não consegui falar com a {}. Tente de novo", "Couldn't reach {}. Try again"),
    "k_guardada": ("Fica cifrada neste computador", "Stored encrypted on this computer"),
    "k_nao_salva": ("Não consegui salvar a chave nesta pasta", "Couldn't save the key in this folder"),
    "remover": ("Remover chave", "Remove key"), "voltar": ("Voltar", "Back"), "pronto": ("Pronto", "Done"),
    "agora_nao": ("Agora não", "Not now"),
    # falar
    "minha_voz": ("Traduzir minha voz", "Translate my voice"),
    "d_minha_voz": ("Aparece no seu balão do VRChat", "Shows in your VRChat chat bubble"),
    "respeitar_mudo": ("Parar quando eu estiver mudo", "Stop while I'm muted"),
    "mandar_original": ("Mandar também o original", "Send the original too"),
    "microfone": ("Microfone", "Microphone"), "mic_padrao": ("Padrão do Windows", "Windows default"),
    "mic_desligado": ("Desligado", "Off"), "mic_pode": ("Pode falar", "Go ahead, talk"),
    "mic_mudo": ("Mudo no VRChat", "Muted in VRChat"), "mic_osc": ("Ligue o OSC no VRChat", "Turn on OSC in VRChat"),
    "mic_osc_como": ("Menu de ação › Opções › OSC › Ativado", "Action Menu › Options › OSC › Enabled"),
    "mic_erro": ("Microfone indisponível", "Microphone unavailable"),
    "vazio_falar": ("O que você disser aparece aqui", "What you say shows up here"),
    # histórico
    "vazio_hist": ("Nenhuma fala ainda", "Nothing said yet"), "voce": ("Você", "You"),
    "limpar": ("Limpar", "Clear"), "copiar_tudo": ("Copiar tudo", "Copy all"), "copiar_n": ("Copiar {}", "Copy {}"),
    "copiado": ("Copiado", "Copied"), "some": ("Some quando você encerra", "Gone when you quit"),
    # visual
    "cinema": ("Cinema", "Cinema"), "tarja": ("Tarja", "Bar"), "vidro": ("Vidro", "Glass"),
    "tamanho": ("Tamanho", "Size"), "tempo": ("Tempo na tela", "Time on screen"),
    "original": ("Mostrar o idioma original", "Show the original language"),
    "travar": ("Travar no lugar", "Lock in place"),
    "d_travar": ("Os cliques passam para o jogo", "Clicks go through to the game"),
    # ajustes
    "interface": ("Idioma do programa", "App language"), "abrir_painel": ("Abrir esta janela ao iniciar",
                                                                            "Open this window on start"),
    "qualidade_pc": ("Reconhecimento no PC", "Recognition on this PC"),
    "leve": ("Leve", "Light"), "preciso": ("Preciso", "Accurate"),
    "d_leve": ("Usa o processador", "Uses the processor"), "d_preciso": ("Usa a placa NVIDIA", "Uses the NVIDIA card"),
    "sem_placa": ("O Preciso pede placa NVIDIA de 4 GB", "Accurate needs a 4 GB NVIDIA card"),
    "pasta": ("Abrir a pasta de dados", "Open the data folder"),
    "nao_oficial": ("Projeto independente, sem ligação com a VRChat Inc.",
                    "Independent project, not affiliated with VRChat Inc."),
    # primeiro uso
    "a_idioma": ("Em que idioma você quer ler?", "Which language do you want to read?"),
    "a_modo": ("Como quer começar?", "How do you want to start?"), "a_mudar": ("Dá para trocar depois",
                                                                               "You can switch later"),
    "m_gratis": ("Grátis", "Free"), "m_gratis_1": ("Sem conta e sem chave", "No account, no key"),
    "m_gratis_2": ("A voz fica no seu PC", "Voices stay on your PC"),
    "m_gratis_3": ("O texto passa pelo Google", "Text goes through Google"),
    "m_chave": ("Com as suas chaves", "With your own keys"),
    "m_chave_1": ("Melhor com sotaque e gíria", "Better with accents and slang"),
    "m_chave_2": ("Você paga direto a cada serviço", "You pay each service directly"),
    "m_chave_3": ("Se o saldo acabar, volta ao grátis", "Falls back to free if credit runs out"),
    "a_baixar": ("Falta só o reconhecimento de voz", "One download left: speech recognition"),
    "a_baixar_d": ("É baixado uma vez e funciona no seu PC", "Downloaded once, runs on your PC"),
    "baixar": ("Baixar {}", "Download {}"), "comecar": ("Começar", "Start"),
    "cancelar": ("Cancelar", "Cancel"),
    "x_rede": ("A internet caiu no meio. Continuo de onde parou", "Connection dropped. It will pick up where it stopped"),
    "x_disco": ("Falta espaço no disco. Libere {}", "Not enough disk space. Free up {}"),
    "x_arquivo": ("O arquivo veio com defeito. Baixe de novo", "The file came damaged. Download it again"),
    "tentar": ("Tentar de novo", "Try again"),
    # overlay e bandeja
    "sem_traducao": ("sem tradução", "not translated"), "abrir": ("Abrir", "Open"),
    "continua": ("Continuo aqui, perto do relógio", "Still running here, by the clock"),
}


class Idioma:
    atual = 0

    def definir(self, cod):
        if cod not in ("pt", "en"):
            cod = "pt" if (locale.getlocale()[0] or "").lower().startswith("port") else "en"
        self.atual = 0 if cod == "pt" else 1
        return cod

    def __call__(self, chave, *args):
        return TEXTOS[chave][self.atual].format(*args)


T = Idioma()


def tamanho(b):
    """2,8 GB ou 480 MB, no jeito de cada idioma."""
    s = f"{b / 1e9:.1f} GB" if b >= 1e9 else f"{b / 1e6:.0f} MB"
    return s.replace(".", ",") if T.atual == 0 else s


def numero(n, casas=0):
    s = f"{n:,.{casas}f}"
    return s.translate(str.maketrans(",.", ".,")) if T.atual == 0 else s
