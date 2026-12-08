# Arduino + Visão Computacional (OpenCV & MediaPipe)

Repositório com projetos integrando **Arduino** (LED RGB e Buzzer) com **Visão Computacional em Python** utilizando **OpenCV** e **MediaPipe**, automatizados com `arduino-cli` e `Makefile`.

---

## Estrutura do Projeto

```text
arduino/
├── Makefile                        # Atalhos para setup, compilação, upload e execução
├── README.md                       # Documentação do projeto
├── led/
│   └── led.ino                     # Teste de hardware (LED RGB + Buzzer)
├── gestos_arduino/
│   └── gestos_arduino.ino          # Sketch Serial para controle de cores por gestos
├── visao_gestos/
│   ├── app.py                      # Detector de gestos (mão direita) com OpenCV + MediaPipe
│   ├── hand_landmarker.task        # Modelo MediaPipe HandLandmarker
│   └── requirements.txt            # Dependências Python
└── cofre/
    ├── cofre.ino                   # Sketch Serial para o cofre (LED + bipes de sucesso/fraude)
    ├── cofre.py                    # Reconhecimento facial (YuNet + SFace) com OpenCV
    └── models/
        ├── face_detection_yunet_2023mar.onnx
        └── face_recognition_sface_2021dec.onnx
```

---

## Hardware e Ligações (Arduino Uno / Compatível)

| Componente | Pino no Arduino | Observações |
| :--- | :---: | :--- |
| **LED RGB — Vermelho (R)** | `2` | Padrão **cátodo comum** (`HIGH` acende, `LOW` apaga) |
| **LED RGB — Verde (G)** | `3` | Use resistores (ex.: `220 Ω`) em cada pino de cor |
| **LED RGB — Azul (B)** | `4` | Se usar **ânodo comum**, inverta `LED_ON` e `LED_OFF` no `.ino` |
| **Buzzer Ativo (`+`)** | `A0` | Pino `-` conectado ao `GND` |

> [!NOTE]
> Placas compatíveis com chip **CH340** aparecem como `Unknown` no `arduino-cli board list`, mas funcionam normalmente informando `--fqbn arduino:avr:uno` e a porta serial (padrão: `COM3`).

---

## Pré-requisitos e Instalação

- **Python 3.11+**
- **Arduino CLI** (`arduino-cli`) com o core `arduino:avr` instalado
- **GNU Make** (`make`)
- **Webcam** conectada ao computador

### 1. Configurar o ambiente Python

```powershell
make setup
```

Esse comando cria o ambiente virtual `.venv` e instala as dependências listadas em `visao_gestos/requirements.txt`:
- `opencv-python` (e `opencv-contrib-python`, necessário para `FaceDetectorYN` e `FaceRecognizerSF`)
- `mediapipe`
- `pyserial`

### 2. Verificar a placa conectada

```powershell
make boards
```

---

## Projetos Incluídos

### 1. Teste de Hardware (`led/led.ino`)

Valida a montagem física do LED RGB e do buzzer em loop contínuo:
1. Acende **Vermelho** (`1s`)
2. Acende **Verde** (`1s`)
3. Acende **Azul** (`1s`)
4. **Apaga** o LED (`0,5s`)
5. **Apita o buzzer** na porta `A0` (`2s`)

**Como enviar para o Arduino:**
```powershell
make upload-led
```

---

### 2. Controle do LED RGB por Gestos (`visao_gestos/` + `gestos_arduino/`)

Usa a webcam para detectar a **mão direita** com o modelo `HandLandmarker` do MediaPipe e contar quantos dedos estão levantados, enviando comandos via Serial (`9600` baud) para o Arduino:

| Gesto (Mão Direita) | Comando Serial | Cor no LED RGB |
| :--- | :---: | :--- |
| Mão fechada (`0` dedos) | `O` | **Apagado** |
| `1` dedo levantado | `R` | **Vermelho** (porta `2`) |
| `2` dedos levantados | `G` | **Verde** (porta `3`) |
| `3` dedos levantados | `B` | **Azul** (porta `4`) |

**Como usar:**
```powershell
make upload   # Envia gestos_arduino/gestos_arduino.ino para o Arduino
make run      # Inicia a câmera (visao_gestos/app.py)
```
- Pressione **`q`** ou **`ESC`** na janela do OpenCV para encerrar (o LED apaga automaticamente ao sair).

---

### 3. Cofre com Reconhecimento Facial (`cofre/`)

Sistema de segurança facial usando **OpenCV YuNet** (detecção de rosto) e **SFace** (extração de *embeddings* faciais e comparação por similaridade de cosseno com limiar `0.363`):

```mermaid
flowchart LR
    A["Abertura da câmera"] --> B["LED Amarelo: Cadastra 1º rosto (5 amostras)"]
    B --> C["Monitoramento ativo"]
    C -->|"Sem rosto"| D["LED Apagado (O)"]
    C -->|"Rosto detectado"| E["LED Amarelo: Processando (3 frames)"]
    E -->|"Similaridade >= 0.363"| F["LED Verde + 2 bipes curtos (Sucesso)"]
    E -->|"Similaridade < 0.363"| G["LED Vermelho + 3 bipes de alerta (Fraude)"]
```

| Estado do Sistema | Comando Serial | LED RGB | Buzzer (`A0`) |
| :--- | :---: | :--- | :--- |
| Cadastrando 1º rosto / processando | `Y` | **Amarelo** (`R` + `G`) | Silencioso |
| Rosto original reconhecido | `G` | **Verde** | **2 bipes curtos** (sucesso) |
| Outro rosto detectado | `R` | **Vermelho** | **3 bipes de alerta** (fraude) |
| Sem rosto na câmera | `O` | **Apagado** | Silencioso |

Ao concluir o cadastro inicial, uma imagem de referência é salva em `cofre/rosto_original.jpg`.

**Como usar:**
```powershell
make upload-cofre   # Envia cofre/cofre.ino para o Arduino
make cofre          # Inicia o cofre (cofre/cofre.py)
```
- Pressione **`r`** para apagar o cadastro atual e registrar um novo rosto original.
- Pressione **`q`** ou **`ESC`** para encerrar.

---

## Comandos do Makefile

| Comando | Descrição |
| :--- | :--- |
| `make` / `make help` | Lista todos os comandos disponíveis |
| `make setup` | Cria o `.venv` e instala as dependências Python |
| `make boards` | Lista as portas e placas conectadas via `arduino-cli` |
| `make upload-led` | Compila e envia `led/led.ino` |
| `make upload` | Compila e envia `gestos_arduino/gestos_arduino.ino` |
| `make run` | Executa o detector de gestos (`visao_gestos/app.py`) |
| `make upload-cofre` | Compila e envia `cofre/cofre.ino` |
| `make cofre` | Executa o cofre facial (`cofre/cofre.py`) |

Caso seu Arduino esteja em outra porta serial ou seja outro modelo, sobrescreva as variáveis na linha de comando:
```powershell
make upload-cofre PORT=COM4 FQBN=arduino:avr:nano
```
