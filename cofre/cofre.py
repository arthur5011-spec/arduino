import time
from pathlib import Path

import cv2
import numpy as np
import serial

# Configuracoes
SERIAL_PORT = "COM3"
BAUD_RATE = 9600
CAMERA_INDEX = 0

MODELS_DIR = Path(__file__).parent / "models"
YUNET_MODEL = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
SFACE_MODEL = MODELS_DIR / "face_recognition_sface_2021dec.onnx"
SAVED_FACE_PATH = Path(__file__).parent / "rosto_original.jpg"

# Limiar oficial do SFace para similaridade de cosseno (>= 0.363 = mesma pessoa)
COSINE_THRESHOLD = 0.363
REGISTER_SAMPLES = 5
PROCESS_FRAMES = 3


def connect_serial(port: str, baud_rate: int):
    """Tenta conectar ao Arduino pela porta Serial."""
    try:
        ser = serial.Serial(port, baud_rate, timeout=1)
        time.sleep(2)  # Aguarda o reset automatico do Arduino
        print(f"[OK] Conectado ao Arduino em {port}")
        return ser
    except serial.SerialException as exc:
        print(f"[AVISO] Nao foi possivel abrir {port}: {exc}")
        print("[AVISO] Executando em modo apenas visual (sem enviar para o Arduino).")
        return None


def send_command(arduino, cmd: str, last_cmd: str | None) -> str:
    """Envia comando para o Arduino apenas quando o estado muda."""
    if cmd != last_cmd:
        if arduino:
            arduino.write(cmd.encode("utf-8"))
        return cmd
    return last_cmd


def extract_face_feature(detector, recognizer, frame):
    """Detecta o maior rosto no frame e retorna (box, feature) ou (None, None)."""
    h, w, _ = frame.shape
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)

    if faces is None or len(faces) == 0:
        return None, None

    # Seleciona o rosto com maior area na imagem
    best_face = max(faces, key=lambda f: f[2] * f[3])
    aligned = recognizer.alignCrop(frame, best_face)
    feature = recognizer.feature(aligned)
    return best_face, feature


def main():
    if not YUNET_MODEL.exists() or not SFACE_MODEL.exists():
        raise FileNotFoundError(
            "Modelos ONNX nao encontrados em cofre/models/. "
            "Verifique face_detection_yunet_2023mar.onnx e face_recognition_sface_2021dec.onnx."
        )

    detector = cv2.FaceDetectorYN_create(
        str(YUNET_MODEL), "", (320, 320), score_threshold=0.8, nms_threshold=0.3
    )
    recognizer = cv2.FaceRecognizerSF_create(str(SFACE_MODEL), "")

    arduino = connect_serial(SERIAL_PORT, BAUD_RATE)
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        if arduino:
            arduino.close()
        raise RuntimeError("Nao foi possivel acessar a webcam.")

    registered_features: list[np.ndarray] = []
    pending_features: list[np.ndarray] = []
    last_cmd: str | None = None
    last_result_cmd: str | None = None

    print("[INFO] Mostre o rosto original para cadastrar no cofre.")
    print("[INFO] Teclas: 'r' = recadastrar rosto | 'q' ou ESC = sair")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        face, feature = extract_face_feature(detector, recognizer, frame)

        banner_color = (60, 60, 60)
        status_text = "Aguardando rosto..."

        # Fase 1: Cadastrando o primeiro rosto identificado
        if len(registered_features) < REGISTER_SAMPLES:
            last_cmd = send_command(arduino, "Y", last_cmd)
            banner_color = (0, 200, 255)  # Amarelo (BGR)

            if face is not None and feature is not None:
                registered_features.append(feature.copy())
                x, y, bw, bh = map(int, face[:4])
                cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 255), 2)
                status_text = (
                    f"Cadastrando rosto original ({len(registered_features)}/{REGISTER_SAMPLES})..."
                )

                if len(registered_features) == REGISTER_SAMPLES:
                    # Salva uma foto do rosto original para referencia
                    crop = frame[max(0, y) : y + bh, max(0, x) : x + bw]
                    if crop.size > 0:
                        cv2.imwrite(str(SAVED_FACE_PATH), crop)
                    last_cmd = send_command(arduino, "G", last_cmd)
                    last_result_cmd = "G"
                    print("[OK] Rosto original cadastrado com sucesso!")
            else:
                status_text = "Posicione o rosto original na camera..."

        # Fase 2: Monitorando rostos que surgirem
        else:
            if face is None or feature is None:
                pending_features.clear()
                last_result_cmd = None
                last_cmd = send_command(arduino, "O", last_cmd)
                status_text = "Cofre ativo - Aguardando rosto..."
                banner_color = (60, 60, 60)
            else:
                x, y, bw, bh = map(int, face[:4])

                if last_result_cmd is None:
                    # Processando novo rosto -> Amarelo
                    pending_features.append(feature.copy())
                    last_cmd = send_command(arduino, "Y", last_cmd)
                    banner_color = (0, 200, 255)
                    cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 255), 2)
                    status_text = f"Processando rosto ({len(pending_features)}/{PROCESS_FRAMES})..."

                    if len(pending_features) >= PROCESS_FRAMES:
                        scores = [
                            max(
                                recognizer.match(
                                    pf, ref, cv2.FaceRecognizerSF_FR_COSINE
                                )
                                for ref in registered_features
                            )
                            for pf in pending_features
                        ]
                        best_score = max(scores)

                        if best_score >= COSINE_THRESHOLD:
                            last_result_cmd = "G"
                            print(f"[ACESSO AUTORIZADO] Similaridade: {best_score:.3f}")
                        else:
                            last_result_cmd = "R"
                            print(f"[FRAUDE DETECTADA] Similaridade: {best_score:.3f}")

                        last_cmd = send_command(arduino, last_result_cmd, last_cmd)
                        pending_features.clear()
                else:
                    # Mantem o estado atual ate o rosto sair de cena
                    score = max(
                        recognizer.match(feature, ref, cv2.FaceRecognizerSF_FR_COSINE)
                        for ref in registered_features
                    )
                    is_match = score >= COSINE_THRESHOLD
                    new_result_cmd = "G" if is_match else "R"

                    if new_result_cmd != last_result_cmd:
                        last_result_cmd = new_result_cmd
                        last_cmd = send_command(arduino, last_result_cmd, last_cmd)

                    if last_result_cmd == "G":
                        banner_color = (0, 180, 0)
                        cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 0), 2)
                        status_text = f"ACESSO AUTORIZADO (sim: {score:.2f})"
                    else:
                        banner_color = (0, 0, 220)
                        cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 0, 255), 2)
                        status_text = f"FRAUDE! Rosto desconhecido (sim: {score:.2f})"

        # Painel superior
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 65), (20, 20, 20), -1)
        cv2.circle(frame, (32, 32), 18, banner_color, -1)
        cv2.circle(frame, (32, 32), 18, (255, 255, 255), 2)
        cv2.putText(
            frame,
            status_text,
            (65, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )

        cv2.imshow("Cofre - Reconhecimento Facial", frame)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        elif key == ord("r"):
            registered_features.clear()
            pending_features.clear()
            last_result_cmd = None
            last_cmd = send_command(arduino, "Y", last_cmd)
            print("[INFO] Cadastro resetado. Mostre o novo rosto original.")

    send_command(arduino, "O", last_cmd)
    if arduino:
        arduino.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
