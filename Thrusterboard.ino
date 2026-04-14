/*
  Blink

  Turns an LED on for one second, then off for one second, repeatedly.

  Most Arduinos have an on-board LED you can control. On the UNO, MEGA and ZERO
  it is attached to digital pin 13, on MKR1000 on pin 6. LED_BUILTIN is set to
  the correct LED pin independent of which board is used.
  If you want to know what pin the on-board LED is connected to on your Arduino
  model, check the Technical Specs of your board at:
  https://www.arduino.cc/en/Main/Products

  modified 8 May 2014
  by Scott Fitzgerald
  modified 2 Sep 2016
  by Arturo Guadalupi
  modified 8 Sep 2016
  by Colby Newman

  This example code is in the public domain.

  https://www.arduino.cc/en/Tutorial/BuiltInExamples/Blink
*/
// #include <Servo.h>
#include <ESP32Servo.h> 
#include <Wire.h>

// #include <SoftwareSerial.h>
uint8_t middle_power = 0x80;
int motor_direction[8] = {1,1,1,1,1,1,1,1};
uint8_t thruster_pwm[8] = {middle_power,middle_power,middle_power,middle_power,middle_power,middle_power,middle_power,middle_power};
int thruster_pin_no[8] = {15,16,17,18,39,40,41,42};
Servo thruster[8];
int count = 0;

unsigned long startMillis;
const unsigned long period = 1000;
const bool failsafe_enabled = false;

// Set up a new SoftwareSerial object
// SoftwareSerial MPU_Serial (rxPin, txPin);
// the setup function runs once when you press reset or power the board
void setup() {
  Serial.begin(115200);
  // pinMode(LED_BUILTIN, OUTPUT);
  // digitalWrite(LED_BUILTIN, HIGH);
  for (int i = 0; i < 8; i++){
    thruster[i].attach(thruster_pin_no[i]);
  }
  Serial.println("ThrusterBoard Inited");
}

// the loop function runs over and over again forever
void loop() {

  if(Serial.available()){
    uint8_t buffer[32]; // Example buffer size of 32 characters
    int buffer_index = 0; // Index to track position in the buffer
    while (Serial.available()) {
    if (buffer_index < sizeof(buffer) - 1) { // Check for buffer overflow
        uint8_t ch = Serial.read();
        buffer[buffer_index] = ch;
        buffer_index++;
      } else {
        // Handle buffer overflow (e.g., print error message)
      }
    }
    if (buffer[0] == 0xff && buffer[9] == 0xaa){
      for(int i = 0; i < 8; i++){
          thruster_pwm[i] = buffer[i+1];
      }
      
    }
    for (int i = 0; i < 8; i++){
      // Serial.write(i);
      Serial.print("T");
      Serial.print(i);
      Serial.print(":");
      Serial.print(thruster_pwm[i]);
      Serial.print("|");
    }
    startMillis = millis();
  }
  count++;
  if (count > 1){
    count = 0;
  }
  if (failsafe_enabled && (millis() - startMillis >= period))  // test whether the period has elapsed
  {
    for(int i = 0; i < 8; i++){
      thruster_pwm[i] = middle_power;
    }
  }
  for (int i = 0; i < 8; i++){
    // Serial.write(i);
    float power = float(thruster_pwm[i] - middle_power) / 128.0;
    // float power = 0;
    thruster[i].writeMicroseconds(1500 + int(400 * power * motor_direction[i]));
  }

  
  delay(1);
}