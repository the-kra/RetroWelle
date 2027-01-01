// RetroWelle - Testprogramm fuer die Inbetriebnahme (Bluetooth -> UKW)
// ---------------------------------------------------------------------
// Das Handy verbindet sich per Bluetooth mit "RetroWelle", der ESP32 gibt die Musik per I2S an den
// PCM5102A, der QN8027 sendet sie auf UKW. Taster A/B (J3) stellen die Frequenz in 0,1-MHz-Schritten.
//
// Arduino-IDE: Board "ESP32 Dev Module", Bibliotheken "ESP32-A2DP" und "audio-tools" (Phil Schatzmann).
// Stand: nach Datenblatt geschrieben, auf der Platine noch NICHT erprobt.
//
// AirPlay / Spotify / WLAN: dafuer statt dieses Programms die fertige Firmware "squeezelite-esp32"
// flashen (siehe README, Abschnitt Firmware).

#include <Wire.h>
#include <Preferences.h>
#include "AudioTools.h"
#include "BluetoothA2DPSink.h"

const int PIN_BCK = 26, PIN_WS = 25, PIN_DATA = 27;   // I2S zum PCM5102A
const int PIN_SDA = 21, PIN_SCL = 22;                  // I2C zum QN8027 (und OLED an J2)
const int PIN_MUTE = 13;                               // PCM5102A XSMT: HIGH = Ton an
const int PIN_LED = 4;                                 // ON AIR
const int PIN_A = 32, PIN_B = 33;                      // Taster gegen GND

const uint8_t QN = 0x2C;                               // I2C-Adresse QN8027
const uint8_t PA_TRGT = 20;                            // 20..75 -> 83..117 dBuV; 20 = kleinste Leistung
// Daempfung auf der Platine: SW3 = 20 dB, SW4 = 10 dB (zusammen 0/10/20/30 dB). Ganz ohne Daempfung nur zum Messen an J6.
float frequenz = 87.9;                                 // MHz, freie Frequenz am Standort waehlen

I2SStream i2s;
BluetoothA2DPSink a2dp(i2s);
Preferences speicher;

void qn(uint8_t reg, uint8_t wert) {
  Wire.beginTransmission(QN);
  Wire.write(reg);
  Wire.write(wert);
  Wire.endTransmission();
}

void sendeAuf(float mhz) {
  uint16_t ch = (uint16_t)lround((mhz - 76.0) / 0.05);          // Kanal = (f - 76 MHz) / 50 kHz
  qn(0x01, ch & 0xFF);
  qn(0x00, 0x20 | ((ch >> 8) & 0x03));                          // TXREQ = 1, Stereo, nicht stumm
}

void senderStart() {
  qn(0x00, 0x80);                 // SWRST: alle Register auf Standard
  delay(20);
  qn(0x04, 0xB2);                 // 24-MHz-Quarz, Eingang 20 kOhm, 0 dB
  qn(0x00, 0x40);                 // RECAL: neu kalibrieren
  qn(0x00, 0x00);
  delay(20);
  qn(0x02, 0x39);                 // Preemphasis 50 us (Europa), Sender bleibt ohne Ton an, Pilot 9 %
  qn(0x10, PA_TRGT & 0x7F);       // Sendeleistung
  sendeAuf(frequenz);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_MUTE, OUTPUT);
  pinMode(PIN_A, INPUT_PULLUP);
  pinMode(PIN_B, INPUT_PULLUP);
  digitalWrite(PIN_MUTE, HIGH);

  speicher.begin("retrowelle", false);
  frequenz = speicher.getFloat("mhz", frequenz);

  Wire.begin(PIN_SDA, PIN_SCL);
  senderStart();
  Serial.printf("RetroWelle sendet auf %.1f MHz\n", frequenz);

  auto cfg = i2s.defaultConfig();
  cfg.pin_bck = PIN_BCK;
  cfg.pin_ws = PIN_WS;
  cfg.pin_data = PIN_DATA;
  i2s.begin(cfg);
  a2dp.start("RetroWelle");
}

void loop() {
  static uint32_t t = 0;
  bool verbunden = a2dp.is_connected();
  // ON AIR: leuchtet bei Verbindung, blinkt langsam beim Warten
  digitalWrite(PIN_LED, verbunden ? HIGH : ((millis() / 600) % 2));

  int schritt = (digitalRead(PIN_A) == LOW) ? -1 : (digitalRead(PIN_B) == LOW) ? 1 : 0;
  if (schritt && millis() - t > 250) {
    t = millis();
    frequenz += 0.1 * schritt;
    if (frequenz < 87.5) frequenz = 108.0;
    if (frequenz > 108.0) frequenz = 87.5;
    sendeAuf(frequenz);
    speicher.putFloat("mhz", frequenz);
    Serial.printf("%.1f MHz\n", frequenz);
  }
  delay(20);
}
