-- Create Database
CREATE DATABASE IF NOT EXISTS resume_screening;
USE resume_screening;

-- Table: users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: resumes
CREATE TABLE IF NOT EXISTS resumes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    filename VARCHAR(255) NOT NULL,
    extracted_text TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Table: jobs
CREATE TABLE IF NOT EXISTS jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    skills_required TEXT NOT NULL,
    description TEXT
);

-- Insert Some Default Jobs
INSERT INTO jobs (title, skills_required, description) VALUES
('Python Developer', 'python, django, flask, sql, api, git, rest', 'Develop and maintain backend systems using Python.'),
('Web Developer', 'html, css, javascript, react, node.js, api', 'Create responsive web applications.'),
('Data Analyst', 'python, sql, excel, tableau, statistics, machine learning', 'Analyze data to discover trends and insights.'),
('UI/UX Designer', 'figma, adobe xd, wireframing, prototyping, html, css', 'Design intuitive user interfaces and user experiences.'),
('Java Developer', 'java, spring boot, sql, hibernate, api', 'Develop robust enterprise applications using Java.')
ON DUPLICATE KEY UPDATE title=title;

-- Table: results
CREATE TABLE IF NOT EXISTS results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    resume_id INT NOT NULL,
    job_id INT NOT NULL,
    score INT NOT NULL,
    matched_skills TEXT,
    missing_skills TEXT,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
);
