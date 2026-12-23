# Gerar o programa

```
python -m venv venv
venv\Scripts\pip install faster-whisper PySide6-Essentials comtypes psutil numpy sounddevice pyinstaller
venv\Scripts\pyinstaller --noconfirm legenda.spec
venv\Scripts\python empacotar.py
```

Use um ambiente sem os pacotes `nvidia-*`: o programa baixa essas bibliotecas sozinho.
O zip sai em `dist\`. Os testes ficam em `testes\`.
