-- Création manuelle (optionnelle) : mysql -u root -p < sql/mysql_setup.sql
CREATE DATABASE IF NOT EXISTS boutique CHARACTER SET utf8mb4;
USE boutique;
CREATE TABLE IF NOT EXISTS produit (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    nom  VARCHAR(100)  NOT NULL,
    prix DECIMAL(10,2) NOT NULL CHECK (prix >= 0)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS client (
    id    INT AUTO_INCREMENT PRIMARY KEY,
    nom   VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE
) ENGINE=InnoDB;
