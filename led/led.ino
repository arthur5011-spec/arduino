// Teste de LED RGB (portas 2, 3, 4) e Buzzer (porta A0)

const int PIN_RED = 2;
const int PIN_GREEN = 3;
const int PIN_BLUE = 4;
const int PIN_BUZZER = A0;

// Para LED RGB cátodo comum: HIGH acende e LOW apaga.
// Se o seu LED for ânodo comum, inverta HIGH e LOW abaixo.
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
  pinMode(PIN_BUZZER, OUTPUT);

  setColor(false, false, false);
  digitalWrite(PIN_BUZZER, LOW);
}

void loop() {
  // 1. Acende vermelho
  setColor(true, false, false);
  delay(1000);

  // 2. Acende verde
  setColor(false, true, false);
  delay(1000);

  // 3. Acende azul
  setColor(false, false, true);
  delay(1000);

  // 4. Apaga o LED
  setColor(false, false, false);
  delay(500);

  // 5. Apita o buzzer por 2 segundos (modo buzzer ativo com digitalWrite)
  digitalWrite(PIN_BUZZER, HIGH);
  delay(2000);
  digitalWrite(PIN_BUZZER, LOW);

  // Pausa antes de repetir o teste
  delay(1000);
}
