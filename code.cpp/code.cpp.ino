#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
const char* ssid = "vinhveo";      // <--- Thay tên Wifi
const char* password = "12345678";     // <--- Thay mật khẩu
String serverUrl = "http://10.216.143.41:5000/api/card_scan"; 
#define SS_PIN  5  
#define RST_PIN 4 
// Test dong bo Github
MFRC522 rfid(SS_PIN, RST_PIN);

void setup() {
  Serial.begin(115200);
  SPI.begin(); 
  rfid.PCD_Init(); 

  // --- KẾT NỐI WIFI ---
  Serial.println("\n--------------------------------");
  Serial.print("Dang ket noi WiFi: ");
  Serial.println(ssid);
  
  WiFi.begin(ssid, password);
  
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n WIFI OK!");
  Serial.print("Dia chi IP ESP32: ");
  Serial.println(WiFi.localIP());
  Serial.println(" HE THONG SAN SANG. HAY QUET THE...");
}

void loop() {
  // 1. Kiểm tra thẻ mới
  if (!rfid.PICC_IsNewCardPresent()) return;
  if (!rfid.PICC_ReadCardSerial()) return;

  // 2. Đọc UID thẻ
  String uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    uid += String(rfid.uid.uidByte[i] < 0x10 ? "0" : "");
    uid += String(rfid.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();
  
  Serial.print(" The: ");
  Serial.println(uid);

  // 3. Gửi lên Server Python
  if(WiFi.status() == WL_CONNECTED){
    HTTPClient http;
    http.begin(serverUrl);
    http.addHeader("Content-Type", "application/json");
    
    // Gửi đi
    int httpCode = http.POST("{\"uid\":\"" + uid + "\"}");
    
    // Xem Server trả lời gì
    if(httpCode == 200) {
      String payload = http.getString();
      Serial.println("Server bao: " + payload);
    } else {
      Serial.print(" Loi HTTP: ");
      Serial.println(httpCode);
    }
    http.end();
  } else {
    Serial.println(" Mat ket noi WiFi!");
  }

  // Chờ 2 giây rồi mới đọc thẻ tiếp
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
  delay(2000); 
}