#include <Servo.h>

Servo myServo; 
#define TRIG_PIN 10
#define ECHO_PIN 11

void setup() {
  Serial.begin(9600);  // Mở giao tiếp serial với tốc độ 9600 bps
  myServo.attach(9); // Gắn servo vào chân 9 của Arduino
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  
  // Đưa servo về 0 độ khi khởi động
  myServo.write(0);  // Quay servo về 0 độ
  delay(500);  // Đợi một chút để servo ổn định
}

void loop() {
  // Gửi tín hiệu ultrasonic
  digitalWrite(TRIG_PIN, LOW);  // Đảm bảo TRIG là LOW
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); // Gửi xung TRIG
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // Đo thời gian hồi tiếp từ ECHO
  long duration = pulseIn(ECHO_PIN, HIGH);  // Đo thời gian ECHO nhận tín hiệu phản hồi

  // Tính toán khoảng cách (cm)
  long distance = duration * 0.034 / 2;

  // Gửi khoảng cách qua cổng serial
  Serial.print("DISTANCE: ");
  Serial.println(distance);  // Gửi giá trị khoảng cách đến Python

  delay(500);  // Đợi một lúc trước khi đo lại

  if (Serial.available() > 0) {  // Kiểm tra xem có dữ liệu đến từ Python không
    String command = Serial.readStringUntil('\n');  // Đọc lệnh từ Python

    if (command == "SERVO 90") {
      myServo.write(90);  // Quay servo 90 độ
      Serial.println("Servo moved to 90 degrees.");
    } 
    else if (command == "SERVO 0") {
      myServo.write(0);   // Quay servo về 0 độ
      Serial.println("Servo moved to 0 degrees.");
    }
  }
}
