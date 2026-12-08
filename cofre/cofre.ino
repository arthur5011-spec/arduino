// Cofre com Reconhecimento Facial
// LED RGB nas portas 2 (Vermelho), 3 (Verde), 4 (Azul)
// Buzzer ativo na porta A0

const int PIN_RED = 2;
const int PIN_GREEN = 3;
const int PIN_BLUE = 4;
const int PIN_BUZZER = A0;

// Para LED RGB catodo comum: HIGH acende e LOW apaga.
// Se o seu LED for anodo comum, inverta HIGH e LOW abaixo.
const int LED_ON = HIGH;
const int LED_OFF = LOW;

void setColor(bool red, bool green, bool blue) {
  digitalWrite(PIN_RED, red ? LED_ON : LED_OFF);
  digitalWrite(PIN_GREEN, green ? LED_ON : LED_OFF);
  digitalWrite(PIN_BLUE, blue ? LED_ON : LED_OFF);
}

void beepSuccess() {
  // Dois bipes curtos para acesso autorizado
  digitalWrite(PIN_BUZZER, HIGH);
  delay(120);
  digitalWrite(PIN_BUZZER, LOW);
  delay(80);
  digitalWrite(PIN_BUZZER, HIGH);
  delay(120);
  digitalWrite(PIN_BUZZER, LOW);
}

void beepFraud() {
  // Tres bipes rapidos de alerta para fraude
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_BUZZER, HIGH);
    delay(200);
    digitalWrite(PIN_BUZZER, LOW);
    delay(100);
  }
}

void setup() {
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_BLUE, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  setColor(false, false, false);
  digitalWrite(PIN_BUZZER, LOW);
  Serial.begin(9600);
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();

    if (cmd == 'Y') {
      // Processando / cadastrando rosto -> Amarelo (Vermelho + Verde)
      setColor(true, true, false);
    } else if (cmd == 'G') {
      // Rosto original reconhecido -> Verde + bipe de sucesso
      setColor(false, true, false);
      beepSuccess();
    } else if (cmd == 'R') {
      // Outro rosto detectado -> Vermelho + bipe de fraude
      setColor(true, false, false);
      beepFraud();
    } else if (cmd == 'O') {
      // Apagado / aguardando
      setColor(false, false, false);
      digitalWrite(PIN_BUZZER, LOW);
    }
  }
}
