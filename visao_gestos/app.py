import math
import time
from pathlib import Path

import cv2
import mediapipe as mp
import serial
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# Configuracoes
SERIAL_PORT = "COM3"
BAUD_RATE = 9600
CAMERA_INDEX = 0
MODEL_PATH = Path(__file__).parent / "hand_landmarker.task"

# Conexoes dos 21 pontos da mao para desenho com OpenCV
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Polegar
    (0, 5), (5, 6), (6, 7), (7, 8),        # Indicador
    (5, 9), (9, 10), (10, 11), (11, 12),   # Medio
    (9, 13), (13, 14), (14, 15), (15, 16), # Anelar
    (13, 17), (17, 18), (18, 19), (19, 20),# Mindinho
    (0, 17),                               # Palma
]

# Mapeamento: quantidade de dedos -> (comando serial, nome da cor, cor BGR no OpenCV)
GESTURE_MAP = {
    0: ("O", "APAGADO", (80, 80, 80)),
    1: ("R", "VERMELHO", (0, 0, 255)),
    2: ("G", "VERDE", (0, 255, 0)),
    3: ("B", "AZUL", (255, 0, 0)),
}


def connect_serial(port: str, baud_rate: int):
    """Tenta conectar ao Arduino pela porta Serial."""
    try:
        ser = serial.Serial(port, baud_rate, timeout=1)
        time.sleep(2)  # Aguarda o reset automatico do Arduino ao abrir a porta
        print(f"[OK] Conectado ao Arduino em {port}")
        return ser
    except serial.SerialException as exc:
        print(f"[AVISO] Nao foi possivel abrir {port}: {exc}")
        print("[AVISO] Executando em modo apenas visual (sem enviar para o Arduino).")
        return None


def distance(p1, p2) -> float:
    return math.hypot(p1.x - p2.x, p1.y - p2.y)


def count_raised_fingers(landmarks) -> int:
    """Conta quantos dedos estao levantados com base nos 21 landmarks."""
    count = 0

    # Polegar: compara distancia da ponta (4) ate a base do mindinho (17)
    if distance(landmarks[4], landmarks[17]) > distance(landmarks[3], landmarks[17]) * 1.15:
        count += 1

    # Indicador, medio, anelar e mindinho: ponta acima da articulacao PIP
    finger_tips = [8, 12, 16, 20]
    finger_pips = [6, 10, 14, 18]
    for tip, pip in zip(finger_tips, finger_pips):
        if landmarks[tip].y < landmarks[pip].y:
            count += 1

    return count


def draw_hand_landmarks(frame, landmarks):
    """Desenha as conexoes e pontos da mao no frame OpenCV."""
    h, w, _ = frame.shape
    points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]

    for start_idx, end_idx in HAND_CONNECTIONS:
        cv2.line(frame, points[start_idx], points[end_idx], (255, 255, 255), 2)

    for px, py in points:
        cv2.circle(frame, (px, py), 5, (0, 200, 255), -1)


def main():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Modelo nao encontrado em {MODEL_PATH}. "
            "Baixe hand_landmarker.task para a pasta visao_gestos."
        )

    arduino = connect_serial(SERIAL_PORT, BAUD_RATE)

    base_options = mp_python.BaseOptions(model_asset_path=str(MODEL_PATH))
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        if arduino:
            arduino.close()
        raise RuntimeError("Nao foi possivel acessar a webcam.")

    last_sent_cmd = None
    last_timestamp_ms = -1
    start_time = time.monotonic()

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Espelha a imagem para ficar natural como um espelho
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            timestamp_ms = int((time.monotonic() - start_time) * 1000)
            if timestamp_ms <= last_timestamp_ms:
                timestamp_ms = last_timestamp_ms + 1
            last_timestamp_ms = timestamp_ms
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            status_text = "Mostre a mao direita (0, 1, 2 ou 3 dedos)"
            indicator_color = (80, 80, 80)

            if result.hand_landmarks and result.handedness:
                for hand_landmarks, handedness_list in zip(
                    result.hand_landmarks, result.handedness
                ):
                    hand_label = handedness_list[0].category_name
                    draw_hand_landmarks(frame, hand_landmarks)

                    # Filtra apenas a mao direita
                    if hand_label == "Right":
                        fingers = count_raised_fingers(hand_landmarks)

                        if fingers in GESTURE_MAP:
                            cmd, color_name, indicator_color = GESTURE_MAP[fingers]
                            status_text = f"Mao Direita: {fingers} dedo(s) -> {color_name}"

                            if cmd != last_sent_cmd:
                                if arduino:
                                    arduino.write(cmd.encode("utf-8"))
                                last_sent_cmd = cmd
                        else:
                            status_text = f"Mao Direita: {fingers} dedos (sem acao)"
                    else:
                        status_text = "Use a MAO DIREITA para controlar o LED"

            # Painel superior com status e indicador de cor
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 70), (20, 20, 20), -1)
            cv2.circle(frame, (35, 35), 20, indicator_color, -1)
            cv2.circle(frame, (35, 35), 20, (255, 255, 255), 2)
            cv2.putText(
                frame,
                status_text,
                (70, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )

            cv2.imshow("Visao Computacional - Gestos Arduino", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # 'q' ou ESC para sair
                break

    if arduino:
        arduino.write(b"O")
        arduino.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
