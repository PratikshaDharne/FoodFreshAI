-- Run once as the MySQL root user:  mysql -u root -p < database/create_user.sql
CREATE DATABASE IF NOT EXISTS foodfresh CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'foodfresh'@'localhost' IDENTIFIED BY 'foodfresh';
GRANT ALL PRIVILEGES ON foodfresh.* TO 'foodfresh'@'localhost';
