# Cloud-Native Inventory & Order Management System

## Overview
A comprehensive containerized backend system that manages users, products, orders, inventory, and activity logs. The system leverages Flask for the REST API, MySQL for relational data management with SQLAlchemy ORM, and MongoDB for NoSQL activity logging.

The UI relies on Bootstrap and demonstrates interacting with both MySQL and NoSQL databases. In this frontend, if asked `sql`, the data is fetched from rows and columns, and if asked `nosql`, the data is fetched from document schemas.

## Features
- **SQL (MySQL)**: Core entities such as Users, Products, Inventory, Orders, and Order Items.
- **MongoDB**: System activity and audit logs (User creation, Orders, Updates etc).
- **ORM (SQLAlchemy)**: Manages relational data querying and migrations.
- **REST APIs**: Full CRUD operations for system entities.
- **Docker**: Containerized architecture for easy local development and deployment. Includes `docker-compose` setup.
- **GitHub Actions CI/CD**: Automated integration testing and linting pipelines.

## Project Structure
```text
.
├── src/                # Backend API code
│   ├── app.py          # Flask entry point
│   ├── config.py       # Configuration management
│   ├── models/         # SQLAlchemy and Mongo models
│   ├── routes/         # REST API routes
│   └── templates/      # Bootstap Frontend template
├── db/                 # DB schema (init.sql)
├── docker/             # Docker configuration files
├── tests/              # Pytest Integration tests
└── docker-compose.yml  # Multi-container setup file
```

## Architecture Diagram

```mermaid
graph TD
    UI[Frontend (Bootstrap)] <-->|REST APIs| API[Flask Backend]
    API <-->|SQLAlchemy ORM| MYSQL[(MySQL Relational Data)]
    API <-->|PyMongo| MONGO[(MongoDB NoSQL Documents)]

    subgraph MySQL Schema
        U(Users) -.-> O(Orders)
        P(Products) -.-> I(Inventory)
        O -.-> OI(Order Items)
        P -.-> OI
    end

    subgraph MongoDB Collection
        L(Activity Logs)
    end
```

## Setup & Running

### Prerequisites
- Docker and Docker Compose
- Make sure ports `5000` (Flask), `3306` (MySQL), and `27017` (MongoDB) are available.

### Run Containers
1. Ensure the `.env` configuration file exists. You can copy the provided `.env.example` if applicable.
2. Build and start the services:
```bash
docker-compose build
docker-compose up -d
```
3. Visit `http://localhost:5000/` to access the Bootstrap frontend interface.
4. Interact with the application to generate logs and data.

### Testing Locally
```bash
# Assuming Python environment is active
pip install -r requirements.txt
flake8 src --count --max-complexity=10 --max-line-length=127 --statistics
PYTHONPATH=src pytest tests/
```