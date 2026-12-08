// Controle do LED RGB (portas 2, 3, 4) via porta Serial para o projeto de Visao Computacional

const int PIN_RED = 2;
const int PIN_GREEN = 3;
const int PIN_BLUE = 4;

// Para LED RGB catodo comum: HIGH acende e LOW apaga.
// Se o seu LED for anodo comum, inverta HIGH e LOW abaixo.
const int LED_ON = HIGH;
const int LED_OFF = LOW;

void setColor(bool red, bool green, bool blue) {
  digitalWrite(PIN_RED, red ? LED_ON : LED_OFF);
  digitalWrite(PIN_GREEN, green ? LED_ON : LED_OFF);
  digitalWrite(PIN_BLUE, blue ? LED_ON : LED_OFF);
}

void setup() {
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_BLUE, OUTPUT);

  setColor(false, false, false);
  Serial.begin(9600);
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();

    if (cmd == 'R' || cmd == '1') {
      setColor(true, false, false);   // 1 dedo -> Vermelho
    } else if (cmd == 'G' || cmd == '2') {
      setColor(false, true, false);   // 2 dedos -> Verde
    } else if (cmd == 'B' || cmd == '3') {
      setColor(false, false, true);   // 3 dedos -> Azul
    } else if (cmd == 'O' || cmd == '0') {
      setColor(false, false, false);  // Mao fechada -> Apagado
    }
  }
}
