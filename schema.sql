CREATE DATABASE IF NOT EXISTS smart_electricity_saver CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_electricity_saver;

CREATE TABLE IF NOT EXISTS appliances (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  device_key VARCHAR(100) NOT NULL UNIQUE,
  is_on BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS readings (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  appliance_id INT NOT NULL,
  power_w DECIMAL(10, 2) NOT NULL,
  voltage_v DECIMAL(8, 2) NULL,
  measured_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  source VARCHAR(20) NOT NULL DEFAULT 'UNKNOWN',
  CONSTRAINT fk_readings_appliance FOREIGN KEY (appliance_id) REFERENCES appliances(id),
  INDEX idx_readings_appliance_time (appliance_id, measured_at)
);

INSERT INTO appliances (name, device_key, is_on) VALUES
  ('Air conditioner', 'esp32-ac-demo', TRUE),
  ('Refrigerator', 'esp32-fridge-demo', TRUE),
  ('Water heater', 'esp32-heater-demo', FALSE)
ON DUPLICATE KEY UPDATE name = VALUES(name);
