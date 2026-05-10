# LivePilot

Sistema de automação de lives para igrejas e canais de retransmissão.

## Funcionalidades

- Agenda de lives com horário de início e fim
- Troca automática de cenas no OBS via WebSocket
- Troca automática da transmissão no YouTube (stream key)
- Controle do Chrome para monitoramento das lives
- Interface gráfica moderna (dark mode)
- Inicialização automática com o Windows

## Instalação

```bash
pip install -r requirements.txt
playwright install chromium
```

## Como usar

```bash
python main.py
```

## Configuração

1. **OBS**: Ative o WebSocket Server no OBS (Ferramentas → WebSocket Server)
2. **YouTube**: Crie um projeto no Google Cloud Console e baixe o `client_secrets.json`
3. **Agenda**: Adicione as lives com horários, cenas e links

## Gerar executável (.exe)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name LivePilot main.py
```
