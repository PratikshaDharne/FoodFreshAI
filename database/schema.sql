-- Reference copy. The API creates these tables itself on startup.
CREATE DATABASE IF NOT EXISTS foodfresh CHARACTER SET utf8mb4;
USE foodfresh;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	full_name VARCHAR(120) NOT NULL, 
	email VARCHAR(190) NOT NULL, 
	password_hash VARCHAR(100) NOT NULL, 
	avatar_id VARCHAR(60), 
	settings JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE chat_messages (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	`role` VARCHAR(10) NOT NULL, 
	content TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE pantry_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	food_name VARCHAR(160) NOT NULL, 
	source VARCHAR(20) NOT NULL, 
	storage VARCHAR(20) NOT NULL, 
	purchase_date DATE NOT NULL, 
	expiry_date DATE, 
	freshness_label VARCHAR(30), 
	freshness_score FLOAT, 
	confidence FLOAT, 
	thumbnail MEDIUMTEXT, 
	details JSON NOT NULL, 
	status VARCHAR(12) NOT NULL, 
	saved_in_time BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE predictions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	predicted_food VARCHAR(60) NOT NULL, 
	food_confidence FLOAT NOT NULL, 
	p_rotten FLOAT NOT NULL, 
	corrected_food VARCHAR(60), 
	latency_ms INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
