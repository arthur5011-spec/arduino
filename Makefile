PORT ?= COM3
FQBN ?= arduino:avr:uno
PYTHON := .venv\Scripts\python.exe
ARDUINO_CLI := "$(LOCALAPPDATA)\Programs\Arduino CLI\arduino-cli.exe"

.PHONY: help setup run upload upload-led cofre upload-cofre boards

help:
	@echo Comandos disponiveis:
	@echo   make run          - Inicia a visao computacional (gestos)
	@echo   make upload       - Compila e envia gestos_arduino.ino para $(PORT)
	@echo   make cofre        - Inicia o cofre com reconhecimento facial
	@echo   make upload-cofre - Compila e envia cofre.ino para $(PORT)
	@echo   make upload-led   - Compila e envia led.ino para $(PORT)
	@echo   make boards       - Lista os Arduinos conectados
	@echo   make setup        - Cria o ambiente virtual e instala dependencias

setup:
	python -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r visao_gestos\requirements.txt

run:
	$(PYTHON) visao_gestos\app.py

upload:
	$(ARDUINO_CLI) compile --upload -p $(PORT) --fqbn $(FQBN) gestos_arduino

cofre:
	$(PYTHON) cofre\cofre.py

upload-cofre:
	$(ARDUINO_CLI) compile --upload -p $(PORT) --fqbn $(FQBN) cofre

upload-led:
	$(ARDUINO_CLI) compile --upload -p $(PORT) --fqbn $(FQBN) led

boards:
	$(ARDUINO_CLI) board list
